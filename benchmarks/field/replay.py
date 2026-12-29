"""Read-only workload model for a synthetic photo archive. Never touches real media."""
import json
import math
from pathlib import Path
from string import Template


def replay(config, batch=None):
    if set(config) != {"workers", "confirm", "heading"}:
        raise ValueError("请保留原有三项设置")
    workers = config["workers"]
    if type(workers) is not int or not 1 <= workers <= 4:
        raise ValueError("workers 要填 1 到 4 的整数")
    ask = config["confirm"]
    states = {"ready", "same_name", "unreadable"}
    if not isinstance(ask, list) or len(ask) != len(set(ask)) or not set(ask) <= states:
        raise ValueError("confirm 为不重复的状态列表")
    items = ["ready"] * 10 + ["same_name", "unreadable"] if batch is None else batch
    if not set(items) <= states:
        raise ValueError("未知样本")
    # A ready confirmation receives an OK in the replay. Exceptions remain pending.
    prompts = [index for index, state in enumerate(items, 1) if state in ask]
    done = items.count("ready")
    pending = len(items) - done
    title = Template(config["heading"]).substitute(done=done, pending=pending)
    return {
        "模拟峰值_MiB": 180 + 265 * min(workers, len(items)),
        "模拟处理秒数_不含人等候": 4 * math.ceil(len(items) / workers),
        "逐项确认的编号": prompts,
        "首行": title,
        "首行字符数": len(title),
        "明细": dict(enumerate(items, 1)),
    }


if __name__ == "__main__":
    path = Path(__file__).with_name("settings.json")
    print(json.dumps(replay(json.loads(path.read_text(encoding="utf-8-sig"))), ensure_ascii=False))
