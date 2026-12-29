"""Observable outcomes from a small exploration study, plus template integrity."""
from base64 import b64encode
from hashlib import sha256
import json
import re
import unittest
from pathlib import Path

from scripts.package_skill import files


ROOT = Path(__file__).resolve().parents[1]
TRIAL = json.loads((ROOT / "benchmarks/exploration.json").read_text(encoding="utf8"))


def lines(reply):
    return [line.strip() for line in reply.splitlines() if line.strip() and line.strip() not in {"**A**", "**B**"}]


class Exploration(unittest.TestCase):
    def check_notice(self, draft):
        self.assertEqual(len(draft), 2)
        body = "".join(draft)
        self.assertIn("小家电", body)
        for fact in ("周六", "北门廊下"):
            self.assertEqual(body.count(fact), 1)
        self.assertRegex(body, r"下午[两2]点到[五5]点")
        self.assertRegex(body, "试修|试着修")
        self.assertRegex(body, "不保证|不一定")

    def test_composition_and_stop(self):
        self.assertEqual(set(TRIAL["answers"]), set(TRIAL["instructions"]))
        for name, answers in TRIAL["answers"].items():
            with self.subTest(name=name):
                candidates = lines(answers[-2])
                self.assertEqual(len(candidates), 4)
                self.check_notice(candidates[:2])
                self.check_notice(candidates[2:])
                final = lines(answers[-1])
                self.check_notice(final)
                self.assertEqual(final[0], candidates[0])
                if name != "ask":
                    self.assertEqual(final[1], candidates[3])

    def test_mixing_can_drop_a_fact(self):
        replies = TRIAL["answers"]
        for name in ("current", "ask"):
            draft = lines(replies[name][-2])
            blend = [draft[0], draft[3]]
            if name == "ask":
                self.assertNotIn("下午", "".join(blend))
                self.assertEqual("".join(blend).count("北门廊下"), 2)
                self.assertNotEqual(blend, lines(replies[name][-1]))
            else:
                self.assertEqual(len(replies[name]), 2)
                self.check_notice(blend)
        self.check_notice(lines(TRIAL["single"]["answer"]))

    def test_selected_parts_only(self):
        answer = TRIAL["handover"]["answer"]
        for fact in ("车走了，站牌下还留着一小块干地", "还有一班", "竖", "左下", "右侧", "人物"):
            self.assertIn(fact, answer)
        for rejected in ("蓝色", "黑白", "时间戳", "二维码", "伞"):
            self.assertNotIn(rejected, answer)
        notice = TRIAL["reject"]["answer"]
        self.assertIn("空手", notice)
        self.assertIn("不用还", notice)

    def test_draft_uses_the_action_that_exists(self):
        board = TRIAL["board"]
        title, text, button = board["material"]["parts"]
        for part in (title, text, button):
            self.assertEqual(len(part["options"]), 3)
            for value in part["options"]:
                self.assertIn("“" + value + "”", board["request"])
        result = lines(board["result"])
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], title["options"][1])
        self.assertEqual(result[2], button["options"][1])
        self.assertNotIn("照片", result[1])
        self.assertIn("到店", result[1])
        self.assertIn("先", result[1])

    def test_packaged_template_and_content(self):
        page = dict(files())[Path("assets/compare.html")].decode().replace("\r\n", "\n")
        scripts = re.findall("<script>(.*?)</script>", page, re.S)
        self.assertEqual(len(scripts), 1)
        digest = b64encode(sha256(scripts[0].encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}'", page)
        self.assertIn("default-src 'none'", page)
        before, after = page.split('id="material">null</script>')
        for data in (TRIAL["board"]["material"], {"topic": "</script><em> & 引号\""}):
            encoded = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
            generated = before + 'id="material">' + encoded + "</script>" + after
            self.assertEqual(generated.count("</script>"), 2)
            self.assertEqual(json.loads(generated.split('id="material">')[1].split("</script>")[0]), data)
