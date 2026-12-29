"""Reproduce the archived first-turn measurements and a local two-way review."""
from math import ceil
from statistics import median

if __package__:
    from .report import OUT, dataset, load, render_blind
else:
    from report import OUT, dataset, load, render_blind


NAMES = {"plain": "直接回答", "core": "0.6 入口", "plus": "0.6 入口与探索参考",
         "live": "Goblin 1.0"}
TITLES = {"ready": "等着印", "taste": "风吹进来", "unknown": "两张单子",
          "delegate": "轮到我念", "trial": "换着念", "literal": "改一个词"}


def data():
    cases = load("judgment/protocol.json")["cases"]
    controls = load("judgment/v060.json")
    later = load("judgment/v100.json")["cases"]
    keys = [case["id"] for case in cases]
    if len(set(keys)) != len(keys) or not set(keys) == controls.keys() == later.keys() == TITLES.keys():
        raise ValueError("Unmatched case or duplicate ID")
    groups = {}
    for case in cases:
        key = case["id"]
        if controls[key].keys() != NAMES.keys() - {"live"}:
            raise ValueError("Expected all three original arms")
        arms = controls[key] | {"live": later[key]}
        for turns in arms.values():
            if len(turns) != 1 + ("reply" in case):
                raise ValueError("Question/answer count differs")
            for row in turns:
                if (not row["text"].strip() or not 0 <= row["cached_input_tokens"] <= row["input_tokens"]
                        or row["output_tokens"] < 1 or not 0 <= row["first_token_ms"] <= row["duration_ms"]):
                    raise ValueError("Invalid archived response or measurements")
        groups[key] = arms
    return cases, groups


def summarize(groups):
    result = {}
    for arm in NAMES:
        rows = [arms[arm][0] for arms in groups.values()]
        duration = sorted(r["duration_ms"] for r in rows)
        result[arm] = {
            "characters": sum(len(r["text"]) for r in rows),
            "input_tokens": sum(r["input_tokens"] for r in rows),
            "cached": sum(r["cached_input_tokens"] for r in rows),
            "output_tokens": sum(r["output_tokens"] for r in rows),
            "median_uncached": median(r["input_tokens"] - r["cached_input_tokens"] for r in rows),
            "median_first_ms": median(r["first_token_ms"] for r in rows),
            "median_ms": median(duration),
            "p95_ms": duration[ceil(.95 * len(duration)) - 1],
        }
    return result


def paired_deltas(groups):
    """Match by case before aggregating. Exclude the scripted confirmation."""
    def metrics(row):
        return {
            "characters": len(row["text"]),
            "uncached_input": row["input_tokens"] - row["cached_input_tokens"],
            "output_tokens": row["output_tokens"],
            "duration_ms": row["duration_ms"],
        }

    differences = {}
    for key, arms in groups.items():
        direct, live = metrics(arms["plain"][0]), metrics(arms["live"][0])
        differences[key] = {k: live[k] - direct[k] for k in direct}
    medians = {k: median(row[k] for row in differences.values())
               for k in next(iter(differences.values()))}
    return differences, medians


def review():
    cases, groups = data()
    names = {k: NAMES[k] for k in ("plain", "live")}
    inputs, steps = [], []
    answers = {k: [] for k in names}
    for case in cases:
        key = case["id"]
        for turn, field in enumerate(("request", "reply"), 1):
            if field not in case:
                continue
            inputs.append(["", case[field]])
            steps.append(dict(scenario=key, title=TITLES[key], turn=turn))
            for arm in names:
                answers[arm].append(groups[key][arm][turn - 1]["text"])
    return render_blind(inputs, answers, "judgment-1.0.0", names, steps)


if __name__ == "__main__":
    cases, groups = data()
    for arm, totals in summarize(groups).items():
        print(NAMES[arm], totals)
    print("同题首轮差值，Goblin 1.0 减去直接回答")
    differences, medians = paired_deltas(groups)
    for key, row in differences.items():
        print(key, row)
    print("同题差值中位数", medians)
    print("另一组 19 题总字符", {arm: sum(map(len, answers))
          for arm, answers in dataset("v100")[2].items()})
    print("额外输入 Token，0.6 入口与探索参考减去只读入口")
    for key, arms in groups.items():
        print(key, arms["plus"][0]["input_tokens"] - arms["core"][0]["input_tokens"])
    OUT.mkdir(exist_ok=True)
    (OUT / "judgment.html").write_bytes(review().encode())
