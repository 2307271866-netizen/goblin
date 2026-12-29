"""Test stateful checks against each dialogue's own answers, including failures."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from benchmarks import turns
from scripts.package_project import contents


class Dialogues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        protocol = turns.load("dialogues/protocol.json")
        cls.cases = protocol["cases"]
        cls.runs = {key: turns.read_run(turns.FOLDER / (key + ".json"), cls.cases)
                    for key in protocol["arms"]}

    def test_archived_dialogues(self):
        self.assertEqual(self.runs.keys(), turns.ARM_NAMES.keys())
        for key, run in self.runs.items():
            with self.subTest(arm=key):
                self.assertTrue(all(turns.checks(run).values()))
        heldout = turns.load("dialogues/transfer.json")
        self.assertEqual(len(heldout["answers"]), len(heldout["turns"]))
        self.assertEqual(len(heldout["answers"]), 3)

    def test_restore_must_use_own_source(self):
        run = deepcopy(self.runs["current"])
        run["copy"][-1] = self.runs["direct"]["copy"][-1]
        self.assertFalse(turns.checks(run)["撤回并改首行"])
        run["copy"][0] = "项目甲\n项目为空"
        run["copy"][1] = run["copy"][0]
        self.assertIsNone(turns.checks(run)["撤回并改首行"])
        run["copy"][0] = "项目甲\n项目乙"
        run["copy"][1] = "项目变了\n项目为空"
        self.assertFalse(turns.checks(run)["局部保留"])
        self.assertIsNone(turns.checks(run)["撤回并改首行"])
        run["scope"][-1] = "说明\nLIMIT = 60"
        self.assertFalse(turns.checks(run)["只给指定代码"])

    def test_reject_missing_or_nontext_turn(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "run.json"
            for invalid in ([], {}, [1, 2, 3], ["x", "y"], ["x", "y", "   "]):
                p.write_text(json.dumps(dict(self.runs["current"], copy=invalid)), encoding="utf8")
                with self.assertRaises(ValueError):
                    turns.read_run(p, self.cases)
            p.write_text("{}", encoding="utf8")
            with self.assertRaises(ValueError):
                turns.read_run(p, self.cases)

    def test_external_pair_is_local_inert_and_separate(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(turns, "OUT", Path(temp)):
            outside = deepcopy(self.runs["current"])
            outside["sync"][1] = "</script><script>alert(1)</script>"
            path = Path(temp) / "private.json"
            path.write_text(json.dumps(outside), encoding="utf8")
            with patch("builtins.print"):
                turns.main([path, turns.FOLDER / "direct.json"])
            text = (Path(temp) / "pair.html").read_text(encoding="utf8")
            self.assertEqual(text.count("</script>"), 1)
            self.assertNotIn(str(path), text)
            self.assertNotIn("https://", text)
            self.assertFalse((Path(temp) / "dialogues.html").exists())

    def test_release_uses_clean_demo_without_sessions(self):
        entries = contents()
        self.assertEqual(entries["demo/sample.md"], entries["benchmarks/dialogues/sample.md"])
        for name, data in entries.items():
            self.assertFalse({".runs", ".omo", "private", "..", ".git"} & set(Path(name).parts))
            self.assertFalse(Path(name).is_absolute())
            if name.startswith("goblin/"):
                self.assertEqual(data, entries["demo/.agents/skills/" + name])
        self.assertNotIn("Goblin-完整回答.txt", entries)
        self.assertNotIn("dist/pair.html", entries)


if __name__ == "__main__":
    unittest.main()
