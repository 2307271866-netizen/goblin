"""Mechanical checks on the staged trials, without a model call or private logs."""
from base64 import b64encode
from hashlib import sha256
import json
from unittest import TestCase
from unittest.mock import patch

from benchmarks import measure
from benchmarks.report import load, render_blind


class Judgment(TestCase):
    def setUp(self):
        self.cases, self.groups = measure.data()

    def test_isolation_and_scope(self):
        protocol = load("judgment/protocol.json")
        self.assertEqual(len(self.cases), len(protocol["order"]))
        self.assertEqual(len(set(map(tuple, protocol["order"]))), 6)
        for order in protocol["order"]:
            self.assertEqual(set(order), protocol["arms"].keys())
        for attempts in self.groups.values():
            self.assertEqual(attempts["plain"][0]["reads"], [])
            self.assertEqual(attempts["core"][0]["reads"], ["core"])
            self.assertEqual(attempts["plus"][0]["reads"], ["core", "exploration"])
            self.assertEqual(set(attempts["live"][0]["reads"]) - {"writing"}, {"core"})
        self.assertEqual(sum(len(t) for a in self.groups.values() for t in a.values()), 28)

    def test_exact_edit_and_actual_followup(self):
        literal = next(case for case in self.cases if case["id"] == "literal")
        for arm in measure.NAMES:
            self.assertEqual(self.groups["literal"][arm][0]["text"], literal["expected"])
            final = self.groups["unknown"][arm][1]["text"].replace(" ", "").replace("2", "两")
            self.assertIn("每人限领两只", final)
            self.assertIn("纸风车请自取", final)
            self.assertIn("无需登记", final)
            self.assertNotIn("一只", final)
            self.assertNotIn("？", final)

    def test_first_turn_totals_exclude_followup(self):
        measured = measure.summarize(self.groups)
        for arm, row in measured.items():
            first = [answers[arm][0] for answers in self.groups.values()]
            self.assertEqual(row["characters"], len("".join(t["text"] for t in first)))
            self.assertEqual(row["p95_ms"], max(t["duration_ms"] for t in first))
        self.assertEqual(measured["plus"]["input_tokens"] - measured["core"]["input_tokens"], 7538)
        self.assertEqual(measured["live"]["characters"], 498)

    def test_wrong_arm_or_missing_followup_fails(self):
        def broken(name):
            value = load(name)
            if name.endswith("v060.json"):
                value["unknown"]["core"].pop()
            return value
        with patch.object(measure, "load", broken), self.assertRaises(ValueError):
            measure.data()

    def test_first_turn_pairs_before_taking_medians(self):
        rows, medians = measure.paired_deltas(self.groups)
        self.assertEqual(rows["literal"], dict(characters=0, uncached_input=1515,
                                                output_tokens=72, duration_ms=5578))
        self.assertEqual(rows["unknown"]["duration_ms"], 6346)
        self.assertEqual(medians, dict(characters=-1.5, uncached_input=1558,
                                       output_tokens=-6, duration_ms=2677.5))
        self.assertEqual(sum(r["duration_ms"] > 0 for r in rows.values()), 4)
        self.assertEqual(sum(rows[k]["characters"] for k in ("taste", "trial")), -326)
        self.assertEqual(sum(r["characters"] for r in rows.values()), 498 - 816)

    def test_page_pairs_real_replies_and_keeps_source_private(self):
        page = measure.review()
        data = json.loads(page.split("steps}=", 1)[1].split(";\n", 1)[0])
        self.assertEqual(set(data["answers"]), {"live", "plain"})
        self.assertEqual(len(data["steps"]), 7)
        for i, step in enumerate(data["steps"]):
            for arm in data["names"]:
                row = self.groups[step["scenario"]][arm][step["turn"] - 1]
                self.assertEqual(data["answers"][arm][i], row["text"])
        self.assertNotIn(".runs/", page)
        self.assertNotIn("cached_input_tokens", page)

    def test_script_and_untrusted_content(self):
        payload = '</script><img src="no"><script>'
        for page in (measure.review(), render_blind([["", payload]], {"a": [payload]}, "test", {"a": "A"})):
            self.assertEqual(page.count("</script>"), 1)
            self.assertNotIn(payload, page)
            script = page.split("<script>", 1)[1].split("</script>", 1)[0]
            digest = b64encode(sha256(script.encode()).digest()).decode()
            self.assertIn(f"script-src 'sha256-{digest}'", page)
            self.assertIn("default-src 'none'", page)
