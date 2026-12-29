import csv
from pathlib import Path


def summary(rows):
    done = entries = 0
    for row in rows:
        entries += 1
        if row["state"] == "好":
            done += 1
    return {"修好": done, "记录": entries}


if __name__ == "__main__":
    with Path(__file__).with_name("log.csv").open(encoding="utf-8", newline="") as source:
        print(summary(csv.DictReader(source)))
