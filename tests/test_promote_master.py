import tempfile
import unittest
from pathlib import Path

from scripts.promote_master import promote


class ProductionPromotionTests(unittest.TestCase):
    def test_promotion_copies_only_production_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "dev"
            target = root / "master"
            (source / "app").mkdir(parents=True)
            (source / "tests").mkdir()
            (source / ".github" / "agents").mkdir(parents=True)
            (source / "scripts").mkdir()
            target.mkdir()

            (source / "app" / "__init__.py").write_text("production app")
            (source / "tests" / "test_app.py").write_text("test-only")
            (source / ".github" / "agents" / "reviewer.agent.md").write_text("dev-only")
            (source / "scripts" / "promote_master.py").write_text("dev-only")
            for name in (".gitignore", "Readme.md", "render.yaml", "requirements.txt", "run.py", "seed.py"):
                (source / name).write_text(name)
            (target / ".git").write_text("worktree pointer")
            (target / "old-file.txt").write_text("remove")

            build_id = promote(source, target)

            self.assertEqual((target / "app" / "__init__.py").read_text(), "production app")
            self.assertEqual((target / "BUILD_ID").read_text().strip(), build_id)
            self.assertTrue((target / ".git").exists())
            self.assertFalse((target / "tests").exists())
            self.assertFalse((target / ".github").exists())
            self.assertFalse((target / "scripts").exists())
            self.assertFalse((target / "old-file.txt").exists())

            (source / "tests" / "test_app.py").write_text("updated dev-only test")
            self.assertEqual(promote(source, target), build_id)


if __name__ == "__main__":
    unittest.main()
