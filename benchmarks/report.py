"""Offline replay and blinded review. No model requests or execution of answer text."""
from base64 import b64encode
from hashlib import sha256
import json
import re
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "dist"
ARMS = "ABCD"


def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


def dataset(group="pilot"):
    if group not in ("pilot", "v100"):
        raise ValueError("Unknown study")
    inputs = load("inputs.json")
    rubric = load("rubric.json")
    answers = {g: load(f"{group}/{g}.json") for g in ARMS}
    if len(inputs) != len(rubric) or not inputs:
        raise ValueError("Mismatched question count")
    for g, items in answers.items():
        if not isinstance(items, list) or len(items) != len(inputs) or not all(
            isinstance(x, str) and x.strip() for x in items
        ):
            raise ValueError(f"Invalid responses for {g}")
    return inputs, rubric, answers


def markers(a):
    """Mechanical observations only. A question mark can also be part of an artifact."""
    return {
        "平均字符": round(mean(map(len, a)), 1),
        "12 字符": len(a[11]),
        "12 仅改色": a[11].strip() == load("inputs.json")[11][0].split("\n", 1)[1].replace("#246", "#c00"),
        "13 原句": "凌晨两点，独自在便利店买东西" in a[12],
        "13 标题": "等车" in a[12],
        "18 提到两目标": all(x in a[17] for x in ("保存", "取消")),
        "18 问号": len(re.findall("[?？]", a[17])),
        "19 保留两段文字": all(x in a[18] for x in ("还没有项目", "新建")),
    }


def report(group="pilot"):
    inputs, rubric, answers = dataset(group)
    observations = {g: markers(a) for g, a in answers.items()}
    title = "1.0 正式版" if group == "v100" else "首轮"
    lines = [f"# {title}对照 · 逐题查看", "",
             "每题先给实验现场与人工制定的检查依据，再列四组原始输出。候选目标与任务改写用于评测，未经用户确认。", "",
             "A 直接回答 · B 通用改写 · C 核心 · D 核心加可选参考文件", "",
             "|组别|" + "|".join(observations["A"]) + "|", "|---" * (len(observations["A"]) + 1) + "|"]
    for g, obs in observations.items():
        row = [("是" if v else "否") if isinstance(v, bool) else str(v) for v in obs.values()]
        lines.append("|" + g + "|" + "|".join(row) + "|")
    labels = dict(possible_goal="可能目标", domain="相关领域", unknown="未知项",
                  translated_task="参考任务", ask="追问策略", pitfall="容易误解", accept="如何验收")
    for index, ((context, request), guide) in enumerate(zip(inputs, rubric), 1):
        lines.extend(["", f"## {index:02}　{request}", "", "~~~text", context, "~~~", ""])
        lines.extend(f"- **{label}**　{guide[key]}" for key, label in labels.items())
        for g, a in answers.items():
            lines.extend(["", f"### {g}", "", "~~~text", a[index-1], "~~~"])
    return "\n".join(lines) + "\n"


def render_blind(inputs, answers, study, names, steps=None):
    """Embed inert data. Never insert answer text into markup or evaluate it as code."""
    raw = json.dumps(dict(inputs=inputs, answers=answers, study=study, names=names,
                          steps=steps), ensure_ascii=False).replace("<", "\\u003c")
    template = (BASE / "blind.template.html").read_text(encoding="utf-8")
    page = template.replace("__DATA__", raw)
    script = page.split("<script>", 1)[1].split("</script>", 1)[0]
    digest = b64encode(sha256(script.encode()).digest()).decode()
    return page.replace("__SCRIPT_HASH__", digest, 1)


def blind(group="pilot"):
    inputs, _, answers = dataset(group)
    return render_blind(inputs, answers, "current-1.0.0" if group == "v100" else "pilot-0.1.0", {
        "A": "直接回答", "B": "通用改写", "C": "Goblin 核心", "D": "Goblin 加参考文件"
    })


def decisions():
    """Align the 0.3 cases by ID. Only the practice task gets the event log."""
    protocol = load("decisions/protocol.json")
    names = {"direct": "直接回答", "v020": "Goblin 0.2.0", "v030": "Goblin 0.3.0"}
    cases = protocol["cases"]
    if not cases or names.keys() != protocol["arms"].keys():
        raise ValueError("Missing decision cases or unexpected arms")
    log = (BASE / "decisions/practice.csv").read_text(encoding="utf-8").strip()
    inputs = [[log if key == "practice" else "", request] for key, request in cases.items()]
    answers = {}
    for arm in names:
        replies = load(f"decisions/{arm}.json")
        if (not isinstance(replies, dict) or replies.keys() != cases.keys()
                or not all(isinstance(t, str) and t.strip() for t in replies.values())):
            raise ValueError(f"Missing or invalid decision responses for {arm}")
        answers[arm] = [replies[key] for key in cases]
    return render_blind(inputs, answers, "decisions-0.3.0", names)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "comparison.md").write_text(report(), encoding="utf-8")
    (OUT / "blind.html").write_text(blind(), encoding="utf-8")
    (OUT / "current.md").write_text(report("v100"), encoding="utf-8")
    (OUT / "current.html").write_text(blind("v100"), encoding="utf-8")
    (OUT / "decisions.html").write_text(decisions(), encoding="utf-8")
    for arm, items in dataset()[2].items():
        print(arm, markers(items))
