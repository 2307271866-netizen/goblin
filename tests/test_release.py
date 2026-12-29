"""Check the public release without relying on Git status or touching a real home."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from scripts import package_skill
from scripts.package_project import PUBLIC, contents, source_files, write_archive


class Release(unittest.TestCase):
    def test_public_list_has_no_local_data(self):
        public = source_files()
        self.assertEqual(len(PUBLIC), len(set(PUBLIC)))
        self.assertEqual(len(public), len(PUBLIC) + 1 + len(package_skill.RESOURCES))
        self.assertEqual(public["demo/sample.md"], public["benchmarks/dialogues/sample.md"])
        self.assertEqual(public["LICENSE"], public["goblin/LICENSE"])
        for name in public:
            path = Path(name)
            self.assertFalse(path.is_absolute() or path.drive)
            self.assertFalse(set(path.parts) & {
                "private", ".runs", ".git", ".omo", ".agents", ".codex", ".aws",
                "__pycache__", "AGENTS.md", "dist",
            })
            self.assertFalse(name.endswith((".jsonl", ".env", ".log", ".zip")))
        self.assertEqual(len(contents()) - len(public), len(package_skill.RESOURCES))

    def test_source_links_and_embedded_resources(self):
        repo = package_skill.ROOT
        entries = source_files()
        for name, data in entries.items():
            if not name.endswith(".md"):
                continue
            for url in re.findall(r"\]\(([^)]+)\)", data.decode()):
                if "://" in url or url.startswith("#"):
                    continue
                dest = (repo / name).parent.joinpath(url.split("#")[0]).resolve()
                key = dest.relative_to(repo).as_posix()
                self.assertTrue(key in entries or any(x.startswith(key + "/") for x in entries),
                                (name, key))
        self.assertTrue(entries["scripts/install.ps1"].startswith(b"\xef\xbb\xbf"))
        for resource in package_skill.RESOURCES:
            self.assertIn("'" + resource.replace("/", "\\") + "'",
                          entries["scripts/install.ps1"].decode("utf-8-sig"))

    def test_text_roundtrip_under_git_attributes(self):
        for name, data in source_files().items():
            # Restoration patches can contain literal carriage returns from historical files.
            if not name.endswith(".patch") and b"\0" not in data:
                self.assertNotIn(b"\r\n", data, name)

    def test_skill_build_ignores_unlisted_notes(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = package_skill.install(temp)
            (dest / "references/notes.md").write_text("personal note", encoding="utf8")
            with patch.object(package_skill, "SOURCE", dest):
                self.assertNotIn(Path("references/notes.md"), dict(package_skill.files()))
                with self.assertRaises(FileExistsError):
                    package_skill.install(temp)
            self.assertEqual((dest / "references/notes.md").read_text(encoding="utf8"), "personal note")

    def test_failed_install_does_not_leave_half_a_skill(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(package_skill, "files",
                              return_value=[(Path("SKILL.md"), b"sample"), (Path("SKILL.md"), b"double")]):
                with self.assertRaises(FileExistsError):
                    package_skill.install(temp)
            self.assertFalse(Path(temp, ".agents/skills/goblin").exists())
            self.assertEqual(list(Path(temp, ".agents").glob("goblin-install-*")), [])

    def test_reproducible_source_archive(self):
        entries = source_files()
        with tempfile.TemporaryDirectory() as folder:
            first = write_archive(Path(folder) / "a.zip", "Goblin", entries)
            second = write_archive(Path(folder) / "b.zip", "Goblin", dict(reversed(entries.items())))
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual({n.removeprefix("Goblin/"): z.read(n) for n in z.namelist()}, entries)
