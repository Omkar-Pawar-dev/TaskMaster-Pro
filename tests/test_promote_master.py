import tempfile
import unittest
from pathlib import Path

from scripts.promote_master import promote


class ProductionPromotionTests(unittest.TestCase):
    def test_promotion_syncs_production_files_and_excludes_dev_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "dev"
            target = root / "master"
            (source / "app" / "__pycache__").mkdir(parents=True)
            (source / "tests").mkdir()
            (source / ".github" / "agents").mkdir(parents=True)
            (source / ".agents" / "skills").mkdir(parents=True)
            (source / ".vscode").mkdir()
            (source / "scripts").mkdir()
            target.mkdir()

            (source / "app" / "__init__.py").write_text("production app", encoding="utf-8")
            (source / "app" / "__pycache__" / "mod.cpython-312.pyc").write_bytes(b"bytecode")
            (source / "tests" / "test_app.py").write_text("test-only", encoding="utf-8")
            (source / ".github" / "agents" / "reviewer.agent.md").write_text("dev-only", encoding="utf-8")
            (source / ".agents" / "skills" / "neon.md").write_text("dev-only", encoding="utf-8")
            (source / ".vscode" / "mcp.json").write_text("{}", encoding="utf-8")
            (source / "scripts" / "promote_master.py").write_text("dev-only", encoding="utf-8")
            (source / "scripts" / "push-dev.ps1").write_text("dev-only", encoding="utf-8")
            for dev_doc in ("AI_PROGRESS.md", "AI_DECISIONS.md", "USER_FLOWS.md", "DEVELOPMENT.md", "skills-lock.json"):
                (source / dev_doc).write_text("dev-only", encoding="utf-8")
            for name in (".gitignore", "Readme.md", "render.yaml", "requirements.txt", "run.py", "seed.py"):
                (source / name).write_text(name, encoding="utf-8")

            (target / ".git").write_text("worktree pointer", encoding="utf-8")
            (target / "old-dir").mkdir()
            (target / "old-dir" / "old-file.txt").write_text("remove", encoding="utf-8")

            build_id = promote(source, target)

            self.assertEqual((target / "app" / "__init__.py").read_text(encoding="utf-8"), "production app")
            self.assertEqual((target / "BUILD_ID").read_text(encoding="utf-8").strip(), build_id)
            self.assertTrue((target / ".git").exists())
            for excluded in (
                "tests",
                ".github",
                ".agents",
                ".vscode",
                "scripts",
                "AI_PROGRESS.md",
                "AI_DECISIONS.md",
                "USER_FLOWS.md",
                "DEVELOPMENT.md",
                "skills-lock.json",
                "old-dir",
            ):
                self.assertFalse((target / excluded).exists(), f"{excluded} should be excluded")
            self.assertFalse((target / "app" / "__pycache__").exists())

            # Updating dev-only files must not change BUILD_ID
            (source / "tests" / "test_app.py").write_text("updated dev-only test", encoding="utf-8")
            self.assertEqual(promote(source, target), build_id)

            # Updating a production file must update target and BUILD_ID
            (source / "app" / "__init__.py").write_text("production app v2", encoding="utf-8")
            new_build_id = promote(source, target)
            self.assertNotEqual(new_build_id, build_id)
            self.assertEqual((target / "app" / "__init__.py").read_text(encoding="utf-8"), "production app v2")


if __name__ == "__main__":
    unittest.main()
