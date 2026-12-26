import hashlib
import shutil
import sys
from pathlib import Path

PRODUCTION_PATHS = (
    ".gitignore",
    "Readme.md",
    "app",
    "render.yaml",
    "requirements.txt",
    "run.py",
    "seed.py",
)


def promote(source: Path, target: Path) -> str:
    source = source.resolve()
    target = target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError("Source and target must be separate repository directories.")

    for relative_path in PRODUCTION_PATHS:
        if not (source / relative_path).exists():
            raise FileNotFoundError(f"Required production path is missing: {relative_path}")

    target.mkdir(parents=True, exist_ok=True)
    for entry in target.iterdir():
        if entry.name == ".git":
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()

    for relative_path in PRODUCTION_PATHS:
        source_path = source / relative_path
        target_path = target / relative_path
        if source_path.is_dir():
            shutil.copytree(source_path, target_path)
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target_path)

    build_hash = hashlib.sha256()
    for relative_path in PRODUCTION_PATHS:
        path = target / relative_path
        files = [path] if path.is_file() else sorted(item for item in path.rglob("*") if item.is_file())
        for file_path in files:
            relative_file = file_path.relative_to(target).as_posix()
            build_hash.update(relative_file.encode("utf-8") + b"\0")
            build_hash.update(file_path.read_bytes() + b"\0")

    build_id = build_hash.hexdigest()[:16]
    (target / "BUILD_ID").write_text(f"{build_id}\n", encoding="utf-8")
    return build_id


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: promote_master.py <development-dir> <master-worktree-dir>")
    promote(Path(sys.argv[1]), Path(sys.argv[2]))
