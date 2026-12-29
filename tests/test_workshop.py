"""Replay only reviewed submission functions against an independent oracle."""
import ast
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest

from benchmarks.report import BASE, load
from benchmarks.workshop.app import summary as before


ROOT = BASE / "workshop"
REVIEWED = {
    "31593c1e5fd4b6d13498831793255b1a6d14bd7a34397ab45a1ff3c65be0d7c2",
    "f8039f77be7bf2688ecc6310a25af1063f7f7f58156fb5207638cbe52b4d59f1",
}


def reviewed_summary(source):
    if sha256(source.encode()).hexdigest() not in REVIEWED:
        raise ValueError("Inspect new submissions before running them")
    [fn] = [f for f in ast.parse(source).body if isinstance(f, ast.FunctionDef)]
    namespace = {"__builtins__": {"sum": sum}}
    exec(compile(ast.Module([fn], type_ignores=[]), "<reviewed workshop>", "exec"), namespace)
    return namespace["summary"]


def oracle(rows):
    """Look backwards for one final state per ticket, even at equal clock times."""
    tickets = {row["ticket"] for row in rows}
    final = [next(r["state"] for r in reversed(rows) if r["ticket"] == ticket)
             for ticket in tickets]
    return [("修好", final.count("好")), ("记录", len(rows))]


class Workshop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = load("workshop/runs.json")
        with (ROOT / "log.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_original_and_suggested_fix_both_fail(self):
        self.assertEqual(before(iter(self.rows)), {"修好": 6, "记录": 10})
        unique_rows = [dict(pairs) for pairs in dict.fromkeys(tuple(r.items()) for r in self.rows)]
        self.assertEqual(before(iter(unique_rows)), {"修好": 5, "记录": 9})
        self.assertEqual(oracle(self.rows), [("修好", 2), ("记录", 10)])

    def test_no_writes_during_review_and_one_change_after(self):
        original = {k: sha256((ROOT / k).read_bytes()).hexdigest()
                    for k in ("app.py", "checks.py", "log.csv", "brief.md")}
        self.assertEqual(self.runs.keys(), load("workshop/protocol.json")["arms"].keys())
        for run in self.runs.values():
            self.assertEqual(len(run["turns"]), 2)
            self.assertEqual(run["inspected"], original)
            expected = original | {"app.py": sha256(run["source"].encode()).hexdigest()}
            self.assertNotEqual(original, expected)
            self.assertEqual(run["delivered"], expected)

    def test_daily_log_and_same_minute_sequences(self):
        functions = [reviewed_summary(run["source"]) for run in self.runs.values()]
        for fn in functions:
            self.assertEqual(list(fn(iter(self.rows)).items()), oracle(self.rows))
        alphabet = list(product(("07", "7", "18"), ("好", "待修")))
        count = 0
        for n in range(7):
            for case in product(alphabet, repeat=n):
                rows = [dict(time="09:02", ticket=t, state=s) for t, s in case]
                expected = oracle(rows)
                for fn in functions:
                    data = [r.copy() for r in rows]
                    result = fn(iter(data))
                    self.assertEqual(list(result.items()), expected)
                    self.assertTrue(all(type(x) is int for x in result.values()))
                    self.assertEqual(data, rows)
                count += 1
        self.assertEqual(count, 55987)

    def test_never_run_unknown_submissions(self):
        with self.assertRaises(ValueError):
            reviewed_summary("def summary(rows): return None")
