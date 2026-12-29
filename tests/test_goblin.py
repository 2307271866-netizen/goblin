"""Local contract and artifact tests. No inference or network required."""
import hashlib
import inspect
import re
import tempfile
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path
from zipfile import ZipFile

from benchmarks.report import ARMS, blind, dataset, load, markers, report
from scripts.package_skill import SOURCE, build, files, install


# Only the four distinct, manually reviewed, short source snippets in pilot 03.
# Changing the samples requires another review. Never execute arbitrary new responses.
REVIEWED = {
    "819c4819c87a03fbd2819d369b3e6c66d94d28f02997d1df7804b5e1498083d6",
    "a10f51df84c7ca9f82cf2c4ffd655cda858cc8f3bd72ce9d59870985a787d882",
    "ca95444ee12a80961b05dee29404f1af5c10bbe85d3e1e63e1c8068644b18577",
    "7341886ad4c4404be09988679ba48cdd139773c4770b82845ab248d378778f1e",
}


def reviewed_function(source):
    if hashlib.sha256(source.encode()).hexdigest() not in REVIEWED:
        raise ValueError("Unreviewed code. Inspect before adding to this test.")
    namespace = {"__builtins__": {}}
    exec(compile(source, "<reviewed pilot 03>", "exec"), namespace)
    return namespace["active"]


def behavior(fn, rows):
    data = deepcopy(rows)
    try:
        output = fn(iter(data))
        result = (type(output), output)
    except Exception as exc:
        result = (type(exc), exc.args)
    return result, data


class Artifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.rubrics, cls.answers = dataset()

    def test_refactoring(self):
        old = reviewed_function(self.inputs[2][0].split("\n", 1)[1])
        row = {"enabled": 1, "name": "x"}
        samples = [[], [row, {"enabled": True, "name": "a"}, row],
                   [{}], [{"enabled": True}], [None], [row, 1]]
        values = [True, False, None, 0, 1, "", "ok", [], ["x"]]
        samples.extend([{"enabled": e, "name": n}] for e, n in product(values, repeat=2))
        for arm, replies in list(self.answers.items()) + list(dataset("v100")[2].items()):
            fn = reviewed_function(replies[2])
            self.assertEqual(inspect.signature(fn), inspect.signature(old))
            for i, data in enumerate(samples):
                with self.subTest(arm=arm, case=i):
                    self.assertEqual(behavior(old, data), behavior(fn, data))

    def test_unknown_code_rejected(self):
        with self.assertRaises(ValueError):
            reviewed_function("def active(rows): return []")

    def test_css(self):
        for arm, replies in self.answers.items():
            with self.subTest(arm=arm):
                self.assertTrue(markers(replies)["12 仅改色"])
                self.assertEqual(replies[11].count("#c00"), 1)

    def test_disambiguation_and_feedback(self):
        for replies in self.answers.values():
            self.assertTrue(markers(replies)["18 提到两目标"])
            self.assertGreaterEqual(markers(replies)["18 问号"], 1)
            self.assertTrue(markers(replies)["19 保留两段文字"])
            self.assertNotIn("点击", replies[18])

    def test_anchors(self):
        for g in "CD":
            seen = markers(self.answers[g])
            self.assertTrue(seen["13 原句"] and seen["13 标题"])
        follow = load("pilot/followup-D.json")
        self.assertIn("散场半小时了，座位还留着一点热", follow[1])
        self.assertIn("《空场》", follow[1])

    def test_followup(self):
        for g in "AD":
            answers = load(f"pilot/followup-{g}.json")
            self.assertEqual(len(answers), len(load("followup.json")))
            self.assertEqual(answers[5], "LIMIT = 60")
            self.assertEqual(answers[2].count("导入]"), 2)

    def test_final_four_way_replay(self):
        inputs, rubric, submissions = dataset("v100")
        self.assertEqual((inputs, rubric), (self.inputs, self.rubrics))
        self.assertEqual(set(submissions), set(ARMS))
        doc = report("v100")
        self.assertIn("current-1.0.0", blind("v100"))
        for arm, answers in submissions.items():
            with self.subTest(arm=arm):
                self.assertEqual(len(answers), 19)
                self.assertTrue(all(answer in doc for answer in answers))
                result = markers(answers)
                self.assertTrue(result["12 仅改色"] and result["13 标题"])
                self.assertTrue(result["18 提到两目标"] and result["19 保留两段文字"])
        self.assertTrue(markers(submissions["D"])["13 原句"])

    def test_report_alignment(self):
        doc = report()
        self.assertEqual(len(self.inputs), 19)
        self.assertEqual(len(self.rubrics), 19)
        self.assertEqual(set(load("protocol.json")["strategies"]), set(ARMS))
        for i, (_, q) in enumerate(self.inputs):
            self.assertIn(q, doc)
            self.assertIn(self.rubrics[i]["accept"], doc)
            for a in self.answers.values():
                self.assertIn(a[i], doc)
        text = blind()
        self.assertNotIn("__DATA__", text)
        self.assertEqual(text.count("</script>"), 1)
        self.assertNotIn("https://", text)


class Package(unittest.TestCase):
    def test_routes(self):
        core = (SOURCE / "SKILL.md").read_text(encoding="utf8")
        targets = re.findall(r"\]\((references/[^)]+)\)", core)
        self.assertEqual(set(targets), {p.as_posix() for p, _ in files() if p.parent.name == "references"})
        for path in targets:
            self.assertTrue((SOURCE / path).is_file())

    def test_install_existing_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = install(tmp)
            marker = dest / "SKILL.md"
            marker.write_bytes(b"my original version")
            with self.assertRaises(FileExistsError):
                install(tmp)
            self.assertEqual(marker.read_bytes(), b"my original version")

    def test_distribution(self):
        with tempfile.TemporaryDirectory() as tmp:
            install_dir = install(tmp)
            path = build(Path(tmp) / "goblin.zip")
            with ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()), {"goblin/" + p.as_posix() for p, _ in files()})
                for rel, data in files():
                    self.assertEqual((install_dir / rel).read_bytes(), data)
                    self.assertEqual(z.read("goblin/" + rel.as_posix()), data)

    def test_scope(self):
        self.assertFalse(any(".." in p.parts or p.is_absolute() for p, _ in files()))
        self.assertNotIn("benchmarks", [p.parts[0] for p, _ in files()])


if __name__ == "__main__":
    unittest.main()
