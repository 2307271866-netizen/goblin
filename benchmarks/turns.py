"""Recheck archived multi-turn runs and render an offline, order-stable review."""
import argparse
import json
from pathlib import Path

if __package__:
    from .report import BASE, OUT, load, render_blind
else:
    from report import BASE, OUT, load, render_blind

ARM_NAMES = {"direct": "直接回答", "previous": "Goblin 0.1.1",
             "draft": "0.2 初稿", "current": "Goblin 0.2.0"}
FOLDER = BASE / "dialogues"


def read_run(path, cases):
    run = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(run, dict) or run.keys() != cases.keys():
        raise ValueError(f"{path.name} must contain {', '.join(cases)}")
    for key, case in cases.items():
        replies = run[key]
        if not (isinstance(replies, list) and len(replies) == len(case["turns"])
                and all(isinstance(t, str) and t.strip() for t in replies)):
            raise ValueError(f"{path.name} / {key}: one nonempty answer per turn required")
    return run


def checks(run):
    """Check literal outputs only. None means no valid comparison is possible."""
    first, middle, last = [[line.rstrip(" ") for line in a.splitlines()] for a in run["copy"]]
    good = (len(first) == 2 and all(s.startswith("项目") and len(s) > 2 for s in first)
            and first[0] != first[1])
    revised = middle == [first[0], "项目为空"] if good else None
    restored = None
    if revised and first[1] != "项目为空":
        restored = last == ["项目列表", first[1]]
    return {"两句格式": good, "局部保留": revised, "撤回并改首行": restored,
            "只给指定代码": run["scope"][-1].strip() == "LIMIT = 60"}


def review_page(cases, runs, names, study):
    inputs, steps = [], []
    answers = {arm: [] for arm in runs}
    sample = (FOLDER / "sample.md").read_text(encoding="utf-8").strip()
    for key, case in cases.items():
        for i, question in enumerate(case["turns"]):
            inputs.append([sample if key == "sync" else "", question])
            steps.append(dict(scenario=key, title=case["title"], turn=i + 1))
            for arm, run in runs.items():
                answers[arm].append(run[key][i])
    return render_blind(inputs, answers, study, names, steps)


def main(pair=None):
    cases = load("dialogues/protocol.json")["cases"]
    if pair:
        files = {"first": pair[0], "second": pair[1]}
        names = {"first": "第一个文件", "second": "第二个文件"}
        study, filename = "custom-pair", "pair.html"
    else:
        names = ARM_NAMES
        files = {k: FOLDER / f"{k}.json" for k in names}
        study, filename = "dialogues-0.2.0", "dialogues.html"
    runs = {key: read_run(path, cases) for key, path in files.items()}
    for arm, run in runs.items():
        sizes = {key: sum(map(len, run[key])) for key in cases}
        print(names[arm], sizes, sum(sizes.values()), checks(run))
    OUT.mkdir(exist_ok=True)
    (OUT / filename).write_text(review_page(cases, runs, names, study), encoding="utf-8")
    print(OUT / filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", nargs=2, type=Path, metavar=("RUN1", "RUN2"),
                        help="Compare two additional local transcript files")
    main(parser.parse_args().pair)
