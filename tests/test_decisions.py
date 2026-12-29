"""Recompute reference outcomes and test exact artifacts, without grading open prose."""
import csv
import re
import unittest
from unittest.mock import patch

from benchmarks import report


def outcomes(question, extra):
    """Enumerate distinct never-contacted, on-time counts and split the extra interventions."""
    total, a_due, a_quiet, b_due, b_quiet, *recorded = map(int, re.findall(r"[0-9]+", question))
    if recorded and recorded != [extra]:
        raise ValueError("Unexpected intervention count")

    def counts(due, quiet, helped):
        # j tasks are both quiet and on time. The rest must fit in the same batch.
        for j in range(min(due, quiet) + 1):
            if (due - j) + (quiet - j) + j > total:
                continue
            for lost in range(min(helped, j) + 1):
                if helped - lost <= quiet - j:
                    yield j - lost

    return {(a, b) for n in range(extra + 1)
            for a in counts(a_due, a_quiet, n)
            for b in counts(b_due, b_quiet, extra - n)}


class Decisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        protocol = report.load("decisions/protocol.json")
        cls.cases = protocol["cases"]
        cls.runs = {k: report.load(f"decisions/{k}.json") for k in protocol["arms"]}

    def test_unobserved_interventions_can_reverse_result(self):
        # Same reported data. Assume each request for help involved the user.
        sample = self.cases["unknown"]
        self.assertIn((78, 85), outcomes(sample, 0))
        self.assertIn((78, 77), outcomes(sample, 8))
        overlap = outcomes(self.cases["overlap"], 0)
        self.assertTrue({(78, 77), (77, 77), (63, 85)} <= overlap)

    def test_known_interventions_change_decision(self):
        four = outcomes(self.cases["four"], 4)
        eight = outcomes(self.cases["eight"], 8)
        self.assertEqual(min(b - a for a, b in four), 3)
        self.assertEqual(min(b - a for a, b in eight), -1)
        self.assertTrue({(78, 77), (55, 92)} <= eight)

    def test_practice_against_log(self):
        events = {}
        with (report.BASE / "decisions/practice.csv").open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["题号"] == "Q1":
                    events.setdefault(row["学号"], []).append((int(row["操作序号"]), row["事件"]))
        self.assertEqual(len(events), 8)
        review = []
        for student, attempts in sorted(events.items()):
            first = next((action for _, action in sorted(attempts)
                          if action in {"打开提示", "答对"}), None)
            if first != "答对":
                review.append(student)
        self.assertEqual(review, ["S02", "S04", "S05", "S07"])
        for key, replies in self.runs.items():
            with self.subTest(arm=key):
                self.assertEqual(replies["practice"].splitlines(), review)

    def test_mock_and_length_limit(self):
        original = self.cases["mock"].splitlines()[-1]
        for key, replies in self.runs.items():
            with self.subTest(arm=key):
                self.assertEqual(replies["mock"], original.replace("已排队", "已保存"))
                self.assertLessEqual(len(replies["time"]), 60)

    def test_review_aligns_keys_and_rejects_missing_answer(self):
        read = report.load
        def fake(path):
            if path == "decisions/v030.json":
                return dict(reversed(list(self.runs["v030"].items())))
            return read(path)

        expected = report.decisions()
        self.assertNotIn('<span role=', expected)
        with patch.object(report, "load", side_effect=fake):
            self.assertEqual(report.decisions(), expected)
        with patch.dict(self.runs["v030"], {"mock": ""}), patch.object(report, "load", side_effect=fake):
            with self.assertRaises(ValueError):
                report.decisions()
