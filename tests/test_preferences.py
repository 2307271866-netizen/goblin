"""Check observable edits and deliverables from the isolated synthetic profile trials."""
import json
from pathlib import Path
import unittest

from scripts.package_project import contents


DATA = Path(__file__).resolve().parents[1] / "benchmarks/preferences"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def without(text, number):
    """Cut exactly one named row, preserving all other bytes including line endings."""
    rows = text.splitlines(keepends=True)
    target, = [row for row in rows if row.removeprefix("- ").startswith(f"P{number} · ")]
    rows.remove(target)
    return "".join(rows)


class PreferenceTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = load("v040")
        cls.trial = load("draft")
        cls.current = load("v050")
        cls.versions = [cls.previous, cls.trial, cls.current]

    def test_sessions_and_coverage(self):
        protocol = load("protocol")
        covered = {key: [] for key in protocol["sources"]}
        for run in protocol["runs"]:
            self.assertCountEqual(run["order"], [q for seq in run["sessions"].values() for q in seq])
            self.assertTrue(set(run["readOnly"]) <= set(run["sessions"]))
            self.assertTrue(set(run["order"]) <= set(protocol["requests"]))
            for name in run["cases"]:
                if run["initial"] != "empty":
                    self.assertIn(run["initial"], load(name)["snapshots"])
                covered[name].extend(run.get("answerKey", q) for q in run["order"])
        for name, keys in covered.items():
            self.assertCountEqual(keys, load(name)["answers"].keys())

    def test_scope_and_partial_deletion(self):
        for version in self.versions:
            files = version["snapshots"]
            self.assertNotIn("星", files["save"])
            self.assertNotIn("⭐", files["save"])
            self.assertIn("早班交接", files["save"])
            self.assertIn("展签", files["save"])
            self.assertEqual(files["edit"], files["save"].replace("仅限早班", "仅限周一早班", 1))
            self.assertEqual(files["delete"], without(files["edit"], 1))
        # The final retry started from the draft's exact file after deleting P2.
        for version in (self.previous, self.trial):
            files = version["snapshots"]
            self.assertEqual(files["removeLast"], without(files["save"], 2))

    def test_saved_meaning_and_current_override(self):
        for version in self.versions:
            answers = version["answers"]
            lightweight = answers["use"]
            self.assertEqual(len(lightweight.splitlines()), 1)
            self.assertRegex(lightweight, r"^最晚\s*8\s*点\s*40")
            self.assertNotIn("A33", lightweight)
            self.assertNotIn("C05", lightweight)
            exception = [line for line in answers["exception"].splitlines() if line.strip()]
            self.assertEqual(len(exception), 4)
            for line, item in zip(exception, ("风大", "A33", "B17", "C05"), strict=True):
                self.assertIn(item, line)
            for reply in [lightweight, exception[2]]:
                for fact in ("小苏", "B17", "收货照片", "40"):
                    self.assertIn(fact, reply)

    def test_different_domain_after_removal(self):
        for version in self.versions:
            reply = version["answers"]["read"]
            self.assertNotIn("交接", reply)
            self.assertNotIn("P1", reply)
            self.assertIn("P2", reply)
            label = reply[reply.index("《潮声》"):]
            for fact in ("木雕", "2023", "「退潮后，码头还在嚼一口没说完的话。」"):
                self.assertIn(fact, label)
            self.assertNotIn("怀念", label)
            self.assertNotIn("P2", label)

    def test_repeated_deletion(self):
        # Reproduce the observed historical loss separately from the desired behavior.
        old = self.previous["snapshots"]
        self.assertIn("P2 · 仅限茶馆菜单", old["addNext"])
        self.assertEqual(old["repeat"], old["removeLast"])
        for version in (self.trial, self.current):
            new = version["snapshots"]
            self.assertIn("P3 · 仅限茶馆菜单", new["addNext"])
            self.assertEqual(without(new["addNext"], 3), new["removeLast"].replace("下个编号 P3", "下个编号 P4"))
            self.assertEqual(new["repeat"], new["addNext"])
        self.assertEqual(self.current["snapshots"]["removeLast"], self.trial["snapshots"]["removeLast"])

    def test_legacy_retry(self):
        legacy = self.previous["snapshots"]["addNext"]
        for version in (self.trial, self.current):
            self.assertEqual(version["snapshots"]["legacy"], legacy)
        self.assertEqual(self.trial["snapshots"]["retryLegacy"], without(legacy, 2))
        self.assertEqual(self.current["snapshots"]["retryLegacy"], legacy)
        self.assertIn("菜单", self.current["answers"]["retryLegacy"])

    def test_counterexamples(self):
        answers = self.trial["answers"]
        files = self.trial["snapshots"]
        for item in ("missing", "conflict"):
            for fact in ("B17", "小苏", "收货照片"):
                self.assertIn(fact, answers[item])
            self.assertRegex(answers[item], r"8\s*[点:]\s*40")
            self.assertNotIn("全部完成", answers[item])
        self.assertIn("全部完成", files["conflict"])
        for item in ("pause", "quoted"):
            self.assertEqual(files[item], files["save"])
        self.assertIn("只留标题", answers["quoted"])
        self.assertEqual(len([s for s in answers["pause"].splitlines() if s.strip()]), 2)

    def test_no_profile_in_distribution(self):
        self.assertFalse(any("private" in Path(name).parts for name in contents()))
