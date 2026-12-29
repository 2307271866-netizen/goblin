"""Run the actual Windows entry point using throwaway home and project directories."""
import os
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.package_skill import ROOT, files


@unittest.skipUnless(os.name == "nt", "Windows PowerShell installer")
class Installer(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(prefix="goblin-setup-")
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.home = self.root / "用户 甲"
        self.home.mkdir()
        self.env = dict(os.environ, USERPROFILE=str(self.home))
        for key in ("CODEX_HOME", "XDG_CONFIG_HOME"):
            self.env.pop(key, None)
        self.codex = self.home / ".codex/skills/goblin"
        self.opencode = self.home / ".config/opencode/skills/goblin"

    def launch(self, *folders, fails=False):
        result = subprocess.run(
            [os.environ["COMSPEC"], "/d", "/c", "call", str(ROOT / "安装Goblin.cmd"), *folders],
            cwd=self.root, env=self.env, input=b"\r\n", capture_output=True, timeout=30)
        self.assertEqual(result.returncode != 0, fails, (result.stdout, result.stderr))

    def check_files(self, dest):
        self.assertEqual({p.relative_to(dest): p.read_bytes()
                          for p in dest.rglob("*") if p.is_file()}, dict(files()))

    def check_user_untouched(self):
        # Windows PowerShell may create empty AppData/Roaming on startup.
        paths = {p.relative_to(self.home).as_posix() for p in self.home.rglob("*")}
        self.assertFalse(paths - {"AppData", "AppData/Roaming"})

    def test_default_and_repeat(self):
        self.launch()
        self.check_files(self.codex)
        self.check_files(self.opencode)
        config = self.home / ".codex/config.toml"
        config.write_bytes(b"keep")
        before = (self.codex / "SKILL.md").stat().st_mtime_ns
        self.launch()
        self.assertEqual(before, (self.codex / "SKILL.md").stat().st_mtime_ns)
        self.assertEqual(config.read_bytes(), b"keep")

    def test_custom_paths_and_conflict_preflight(self):
        self.env.update(CODEX_HOME=str(self.home / "cx"), XDG_CONFIG_HOME=str(self.home / "xdg"))
        c = self.home / "cx/skills/goblin"
        o = self.home / "xdg/opencode/skills/goblin"
        self.launch()
        self.check_files(c)
        self.check_files(o)
        (o / "references/writing.md").write_bytes(b"custom")
        self.env["CODEX_HOME"] = str(self.home / "different")
        self.launch(fails=True)
        self.assertFalse((self.home / "different").exists())
        self.assertEqual((o / "references/writing.md").read_bytes(), b"custom")
        self.assertFalse(self.codex.exists() or self.opencode.exists())

    def test_project_folder_and_shared_copy(self):
        project = self.root / "项目 [v1] & 资料"
        project.mkdir()
        self.launch(project)
        self.check_files(project / ".agents/skills/goblin")
        self.check_user_untouched()
        self.launch(self.home)
        self.launch()
        self.assertFalse(self.codex.exists() or self.opencode.exists())
        self.check_files(self.home / ".agents/skills/goblin")

    def test_missing_project_cannot_fall_back_to_user(self):
        self.launch(self.root / "missing", fails=True)
        self.check_user_untouched()
        self.assertFalse((self.root / "missing").exists())

    def test_portable_session_uses_only_requested_project(self):
        # Replace the interactive client with a local capture of its startup context.
        fake = self.root / "bin"
        fake.mkdir()
        record = self.root / "observed.txt"
        (fake / "opencode.cmd").write_text(
            '@echo off\nchcp 65001 > nul\ncd > "%TEST_OUTPUT%"\n'
            'set OPENCODE_CONFIG_CONTENT >> "%TEST_OUTPUT%"\nexit /b 0\n',
            encoding="ascii")
        self.env.update(PATH=str(fake) + os.pathsep + os.environ["PATH"], TEST_OUTPUT=str(record))
        self.env.pop("OPENCODE_CONFIG_CONTENT", None)
        target = self.root / "项目 [测试] & 资料"
        target.mkdir()

        def launch(folder):
            return subprocess.run(
                [os.environ["COMSPEC"], "/d", "/c", "call", str(ROOT / "免安装打开OpenCode.cmd"), folder],
                cwd=self.root, env=self.env, input=b"\r\n", capture_output=True, timeout=30)

        run = launch(target)
        self.assertEqual(run.returncode, 0, run.stderr)
        location, config = record.read_text(encoding="utf8").splitlines()
        self.assertEqual(Path(location), target)
        self.assertEqual(json.loads(config.split("=", 1)[1]), {"skills": {"paths": [str(ROOT / "goblin")]}})
        self.assertFalse(list(target.iterdir()))
        self.check_user_untouched()
        record.unlink()
        self.assertNotEqual(launch(target / "missing").returncode, 0)
        self.env["OPENCODE_CONFIG_CONTENT"] = '{"existing":"keep"}'
        self.assertNotEqual(launch(target).returncode, 0)
        self.assertFalse(record.exists())
