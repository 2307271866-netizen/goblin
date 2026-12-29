"""Assemble the offline release from named public files, independent of Git state."""
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks import measure, report, turns
from scripts.package_skill import build, files


# Don't walk project directories. They may contain private prompts, reviews or host sessions.
PUBLIC = """
.gitignore .gitattributes README.md CHANGELOG.md LICENSE demo/README.md
安装Goblin.cmd scripts/install.ps1 使用说明.txt 免安装打开OpenCode.cmd scripts/open.ps1
docs/architecture.md docs/evaluation.md docs/interaction-study.md docs/multiturn.md
docs/research.md docs/roadmap.md docs/decisions.md docs/fieldwork.md docs/preferences.md docs/exploration.md
docs/judgment.md docs/acceptance.md docs/why-goblin.md docs/Goblin.pdf
scripts/package_skill.py scripts/package_project.py
tests/blind.mjs tests/test_goblin.py tests/test_dialogues.py tests/test_installer.py tests/test_decisions.py
tests/test_fieldwork.py tests/test_preferences.py tests/test_exploration.py
tests/check_compare.py tests/compare.browser.js tests/blind.browser.js
tests/test_judgment.py tests/test_workshop.py tests/test_release.py
benchmarks/measure.py benchmarks/judgment/protocol.json benchmarks/judgment/v060.json benchmarks/judgment/v100.json
benchmarks/workshop/app.py benchmarks/workshop/brief.md benchmarks/workshop/checks.py
benchmarks/workshop/log.csv benchmarks/workshop/protocol.json benchmarks/workshop/runs.json
benchmarks/report.py benchmarks/turns.py benchmarks/blind.template.html
benchmarks/inputs.json benchmarks/rubric.json benchmarks/protocol.json benchmarks/followup.json
benchmarks/pilot/A.json benchmarks/pilot/B.json benchmarks/pilot/C.json benchmarks/pilot/D.json
benchmarks/v100/A.json benchmarks/v100/B.json benchmarks/v100/C.json benchmarks/v100/D.json
benchmarks/pilot/followup-A.json benchmarks/pilot/followup-D.json benchmarks/pilot/restore-0.1.0.patch
benchmarks/dialogues/current.json benchmarks/dialogues/direct.json benchmarks/dialogues/draft.json
benchmarks/dialogues/previous.json benchmarks/dialogues/protocol.json benchmarks/dialogues/sample.md
benchmarks/dialogues/transfer.json benchmarks/dialogues/restore-0.1.1.patch
benchmarks/dialogues/restore-0.2-draft.patch benchmarks/dialogues/restore-0.2.0.patch
benchmarks/decisions/protocol.json benchmarks/decisions/practice.csv
benchmarks/decisions/direct.json benchmarks/decisions/v020.json benchmarks/decisions/v030.json
benchmarks/dialogues/restore-0.3.0.patch benchmarks/dialogues/restore-0.4.0.patch
benchmarks/dialogues/restore-0.5-draft.patch benchmarks/dialogues/restore-0.5.0.patch
benchmarks/dialogues/restore-0.6.0.patch
benchmarks/exploration.json
benchmarks/preferences/protocol.json benchmarks/preferences/v040.json
benchmarks/preferences/draft.json benchmarks/preferences/v050.json
benchmarks/fieldwork.py benchmarks/field/protocol.json benchmarks/field/settings.json
benchmarks/field/replay.py benchmarks/field/direct.json benchmarks/field/v030.json benchmarks/field/v040.json
""".split()


def source_files():
    """Public source tree, with synthetic demo material and no installed mirrors."""
    entries = {}
    for name in PUBLIC:
        path = ROOT / name
        if (name in entries or path.resolve() != path.absolute()
                or ROOT not in path.resolve().parents or not path.is_file()):
            raise ValueError(f"Unexpected release path: {path}")
        entries[name] = path.read_bytes()
    # Publish a clean demo, even after users have tried the editing exercise.
    entries["demo/sample.md"] = entries["benchmarks/dialogues/sample.md"]
    for rel, data in files():
        entries["goblin/" + rel.as_posix()] = data
    if entries["goblin/LICENSE"] != entries["LICENSE"]:
        raise ValueError("License mismatch")
    return entries


def contents():
    entries = source_files()
    for name, data in list(entries.items()):
        if name.startswith("goblin/"):
            entries["demo/.agents/skills/" + name] = data
    return entries


def write_archive(dest, folder, entries):
    with ZipFile(dest, "w") as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(folder + "/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    return dest


def release():
    entries = contents()
    version = re.search(r'^  version: "(\d+\.\d+\.\d+)"\r?$',
                        entries["goblin/SKILL.md"].decode(), re.M)[1]
    folder = "Goblin-" + version
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    build(out / "goblin.zip")
    (out / "拼一稿.html").write_bytes(entries["goblin/assets/compare.html"])
    windows = {name: entries[name] for name in ("安装Goblin.cmd", "scripts/install.ps1", "使用说明.txt",
                                               "免安装打开OpenCode.cmd", "scripts/open.ps1", "LICENSE")}
    windows.update({name: data for name, data in entries.items() if name.startswith("goblin/")})
    write_archive(out / (folder + "-Windows.zip"), folder, windows)
    (out / "comparison.md").write_bytes(report.report().encode())
    (out / "blind.html").write_bytes(report.blind().encode())
    (out / "current.md").write_bytes(report.report("v100").encode())
    (out / "current.html").write_bytes(report.blind("v100").encode())
    (out / "decisions.html").write_bytes(report.decisions().encode())
    (out / "judgment.html").write_bytes(measure.review().encode())
    turns.main()
    for name in ("comparison.md", "blind.html", "dialogues.html", "decisions.html",
                 "current.html", "current.md", "judgment.html", "拼一稿.html", "goblin.zip"):
        entries["dist/" + name] = (out / name).read_bytes()
    return write_archive(out / (folder + "-project.zip"), folder, entries)


if __name__ == "__main__":
    print(release())
