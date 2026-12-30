#!/usr/bin/env python3
"""Test cho cwf: cài vào thư mục home giả, không đụng ~/.claude thật."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home, self.repo = self.root / "home", self.root / "repo"
        self.claude = self.home / ".claude"
        self.claude.mkdir(parents=True)
        shutil.copytree(REPO, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    def cwf(self, *args, code=0, program=None):
        env = {**os.environ, "HOME": str(self.home), "PYTHONDONTWRITEBYTECODE": "1"}
        command = [str(program)] if program else [sys.executable, str(self.repo / "bin" / "cwf")]
        done = subprocess.run([*command, *args], capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def settings(self):
        return json.loads((self.claude / "settings.json").read_text())

    def snapshot(self):
        return {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}

    def backups(self, name):
        return [p.read_text() for p in (self.claude / "backups").rglob(name)]

    def make_project(self):
        project = self.root / "project"
        project.mkdir()
        subprocess.run([*GIT, "init", "-q", str(project)], check=True)
        return project

    def test_dry_run_writes_nothing(self):
        self.cwf("install", "--dry-run")
        self.assertEqual(self.snapshot(), {})

    def test_new_machine_through_install_sh(self):
        self.cwf(program=self.repo / "install.sh")
        for source in (self.repo / "src").rglob("*"):
            if source.is_file() and source.name != "settings.json":
                self.assertEqual((self.claude / source.relative_to(self.repo / "src")).read_bytes(),
                                 source.read_bytes())
        self.assertEqual(self.settings()["attribution"], {"commit": "", "pr": ""})
        self.assertIn("Khớp", self.cwf("check"))
        self.assertIn("đang cài 1.", self.cwf("version", program=self.home / ".local/bin/cwf"))

    def test_second_install_changes_nothing(self):
        self.cwf("install")
        before = self.snapshot()
        self.assertIn("0 file thay đổi", self.cwf("install"))
        self.assertEqual(self.snapshot(), before)

    def test_keeps_existing_settings_and_backs_up(self):
        (self.claude / "CLAUDE.md").write_text("quy tắc cũ")
        other = {"matcher": "Edit", "hooks": [{"type": "command", "command": "khac"}]}
        (self.claude / "settings.json").write_text(json.dumps({"model": "x", "hooks": {"PreToolUse": [other]}}))
        self.cwf("install")
        self.assertEqual(self.settings()["model"], "x")
        self.assertEqual(self.settings()["hooks"]["PreToolUse"][0], other)
        self.assertEqual(len(self.settings()["hooks"]["PreToolUse"]), 2)
        self.assertEqual(self.backups("CLAUDE.md"), ["quy tắc cũ"])

    def test_broken_settings_stops_before_any_change(self):
        (self.claude / "settings.json").write_text("{hong")
        before = self.snapshot()
        self.assertIn("không phải JSON", self.cwf("install", code=1))
        self.assertEqual(self.snapshot(), before)

    def test_failing_hook_is_not_installed(self):
        (self.repo / "src/hooks/guard.py").write_text("def reason_to_block(payload):\n    return None\n")
        self.assertIn("Hook không đạt", self.cwf("install", code=1))
        self.assertEqual(self.snapshot(), {})

    def test_check_reports_local_edit_and_install_keeps_a_copy(self):
        self.cwf("install")
        (self.claude / "CLAUDE.md").write_text("sửa tay")
        self.assertIn("bị sửa tay", self.cwf("check", code=1))
        self.assertIn("đã bị sửa tay", self.cwf("install"))
        self.assertEqual(self.backups("CLAUDE.md"), ["sửa tay"])
        self.cwf("check")

    def test_file_dropped_from_repo_is_removed_but_user_skill_stays(self):
        self.cwf("install")
        mine = self.claude / "skills/cua-toi/SKILL.md"
        mine.parent.mkdir()
        mine.write_text("x")
        shutil.rmtree(self.repo / "src/skills/report")
        self.assertIn("không còn trong repo", self.cwf("check", code=1))
        self.cwf("install")
        self.assertFalse((self.claude / "skills/report").exists())
        self.assertTrue(mine.exists())
        self.cwf("check")

    def test_project_file(self):
        project = self.make_project()
        (project / "CLAUDE.md").write_text("cũ")
        self.cwf("install", "--project", "example", str(project))
        source = self.repo / "projects/example/CLAUDE.md"
        self.assertEqual((project / "CLAUDE.md").read_bytes(), source.read_bytes())
        self.assertIn("cũ", self.backups("CLAUDE.md"))
        source.write_text("bản mới")
        self.assertIn("repo có bản mới hơn", self.cwf("check", code=1))
        self.cwf("install")  # dự án đã cài thì được cập nhật cùng, không cần nêu lại
        self.assertEqual((project / "CLAUDE.md").read_text(), "bản mới")

    def test_project_file_tracked_by_git_is_refused(self):
        project = self.make_project()
        (project / "CLAUDE.md").write_text("của repo")
        subprocess.run([*GIT, "-C", str(project), "add", "-f", "CLAUDE.md"], check=True)
        self.assertIn("không ghi đè", self.cwf("install", "--project", "example", str(project), code=1))
        self.assertEqual((project / "CLAUDE.md").read_text(), "của repo")
        self.assertEqual(self.snapshot(), {})

    def test_uninstall(self):
        (self.claude / "settings.json").write_text('{"model": "x"}')
        self.cwf("install")
        mine = self.claude / "skills/cua-toi/SKILL.md"
        mine.parent.mkdir()
        mine.write_text("x")
        before = self.snapshot()
        self.cwf("uninstall", "--dry-run")
        self.assertEqual(self.snapshot(), before)
        self.cwf("uninstall")
        self.assertEqual(self.settings()["model"], "x")
        self.assertEqual(self.settings()["hooks"]["PreToolUse"], [])
        self.assertFalse((self.claude / "hooks").exists())
        self.assertEqual([p.name for p in (self.claude / "skills").iterdir()], ["cua-toi"])
        self.assertFalse((self.home / ".local/bin/cwf").is_symlink())

    def test_update_pulls_and_installs(self):
        subprocess.run([*GIT, "init", "-q", "-b", "main", str(self.repo)], check=True)
        subprocess.run([*GIT, "-C", str(self.repo), "add", "-A"], check=True)
        subprocess.run([*GIT, "-C", str(self.repo), "commit", "-qm", "one"], check=True)
        source = self.repo
        clone = self.root / "clone"
        subprocess.run([*GIT, "clone", "-q", str(source), str(clone)], check=True)
        self.repo = clone
        self.cwf("install")
        (source / "VERSION").write_text("1.1.0\n")
        (source / "src/CLAUDE.md").write_text("bản mới")
        subprocess.run([*GIT, "-C", str(source), "commit", "-qam", "two"], check=True)
        self.cwf("update")
        self.assertEqual((self.claude / "CLAUDE.md").read_text(), "bản mới")
        self.assertIn("1.1.0", self.cwf("check"))


if __name__ == "__main__":
    unittest.main()
