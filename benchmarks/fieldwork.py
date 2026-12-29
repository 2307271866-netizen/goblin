"""Prepare isolated field trials, or replay the archived settings without model calls."""
import argparse
import json
import shutil
from pathlib import Path

if __package__:
    from .field.replay import replay
else:
    from field.replay import replay

BASE = Path(__file__).resolve().parent / "field"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


PROTOCOL = read(BASE / "protocol.json")
ORIGINAL = read(BASE / "settings.json")


def prepare(folder, case):
    """Create a new disposable copy. Never change an existing project."""
    notes = PROTOCOL["cases"][case]
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("replay.py", "settings.json"):
        shutil.copyfile(BASE / name, folder / name)
    (folder / "交接.md").write_text(PROTOCOL["handoff"], encoding="utf-8")
    for field, filename in [("original", "01-用户原话.txt"), ("update", "02-用户补充.txt")]:
        if field in notes:
            (folder / filename).write_text(notes[field], encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--case", choices=PROTOCOL["cases"])
    args = parser.parse_args()
    if args.prepare is not None:
        if not args.case:
            parser.error("--case is required with --prepare")
        prepare(args.prepare, args.case)
        print(args.prepare)
        return
    for arm in PROTOCOL["arms"]:
        for key, trial in read(BASE / (arm + ".json")).items():
            if args.case and args.case != key:
                continue
            result = replay(trial["settings"])
            result.pop("明细")
            print(arm, key, json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
