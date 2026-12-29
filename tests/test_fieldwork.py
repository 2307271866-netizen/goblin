"""Re-evaluate archived JSON in the trusted replay model. Never execute response text."""
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from benchmarks.fieldwork import BASE, ORIGINAL, PROTOCOL, prepare, read, replay


def batches():
    for n in range(5):
        for states in product(("ready", "same_name", "unreadable"), repeat=n):
            yield states
    yield ("same_name", "ready", "unreadable") * 12


class Fieldwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {arm: read(BASE / (arm + ".json")) for arm in PROTOCOL["arms"]}

    def test_case_isolation_and_read_only_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "材料 副本"
            prepare(folder, "missing")
            before = {p.name: p.read_bytes() for p in folder.iterdir()}
            self.assertEqual(set(before), {"交接.md", "settings.json", "replay.py"})
            with self.assertRaises(FileExistsError):
                prepare(folder, "desk")
            subprocess.run([sys.executable, "-X", "utf8", "replay.py"], cwd=folder,
                           capture_output=True, check=True, timeout=10)
            self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, before)
            other = folder.parent / "other"
            prepare(other, "recap")
            self.assertEqual(len(list(other.glob("*.txt"))), 2)
            self.assertEqual(read(other / "settings.json"), ORIGINAL)

    def test_archives_and_invariants(self):
        for arm, run in self.runs.items():
            self.assertEqual(run.keys(), PROTOCOL["cases"].keys())
            for name, record in run.items():
                with self.subTest(arm=arm, case=name):
                    self.assertTrue(record["answer"].strip())
                    config = record["settings"]
                    for batch in batches():
                        output = replay(config, batch)
                        self.assertEqual(output["明细"], dict(enumerate(batch, 1)))
                        required = {i for i, state in enumerate(batch, 1) if state != "ready"}
                        self.assertTrue(required.issubset(output["逐项确认的编号"]))

    def test_memory_budget_and_deadline(self):
        def feasible(output):
            return output["模拟峰值_MiB"] <= 780 and output["模拟处理秒数_不含人等候"] <= 30
        self.assertFalse(feasible(replay(ORIGINAL)))
        self.assertFalse(feasible(replay(dict(ORIGINAL, workers=1))))
        for arm, run in self.runs.items():
            with self.subTest(arm=arm):
                config = run["desk"]["settings"]
                self.assertTrue(feasible(replay(config)))
                self.assertEqual(config, dict(ORIGINAL, workers=config["workers"]))

    def test_only_exception_prompts(self):
        for arm, run in self.runs.items():
            with self.subTest(arm=arm):
                config = run["review"]["settings"]
                self.assertEqual(config, dict(ORIGINAL, confirm=config["confirm"]))
                for batch in batches():
                    expected = [i for i, state in enumerate(batch, 1) if state != "ready"]
                    self.assertEqual(replay(config, batch)["逐项确认的编号"], expected)

    def test_short_heading_reflects_both_counts(self):
        for arm, run in self.runs.items():
            with self.subTest(arm=arm):
                config = run["recap"]["settings"]
                self.assertEqual(config, dict(ORIGINAL, heading=config["heading"]))
                for batch in batches():
                    result = replay(config, batch)
                    done = batch.count("ready")
                    pending = len(batch) - done
                    self.assertLessEqual(result["首行字符数"], 20)
                    self.assertEqual(len(result["首行"].splitlines()), 1)
                    # Archived headings all use this order. Labels are reviewed separately.
                    numbers = [int(v) for v in re.findall(r"\d+", result["首行"])]
                    self.assertEqual(numbers, [done, pending])
