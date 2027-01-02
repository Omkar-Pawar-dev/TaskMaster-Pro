import hashlib
import os
import sys
from pathlib import Path

EXCLUDED_TOP_LEVEL = frozenset({
    ".git",
    ".github",
    ".agents",
    ".vscode",
    ".cursor",
    ".deslop",
    "tests",
    "scripts",
    "node_modules",
    "__pycache__",
    "AI_PROGRESS.md",
    "AI_DECISIONS.md",
    "USER_FLOWS.md",
    "DEVELOPMENT.md",
    "skills-lock.json",
    "BUILD_ID",
})

EXCLUDED_DIR_NAMES = frozenset({
    ".git",
    "__pycache__",
    "node_modules",
})

EXCLUDED_SUFFIXES = (
    ".pyc",
    ".pyo",
    ".test.mjs",
)


def _is_excluded(rel_path: Path) -> bool:
    parts = rel_path.parts
    if not parts:
        return True
    if parts[0] in EXCLUDED_TOP_LEVEL:
        return True
    if any(part in EXCLUDED_DIR_NAMES for part in parts):
        return True
    if rel_path.name.endswith(EXCLUDED_SUFFIXES):
        return True
    return False


def _collect_files(root: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    if not root.exists():
        return files
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        dirnames[:] = sorted(
            name
            for name in dirnames
            if not _is_excluded((current / name).relative_to(root))
        )
        for name in sorted(filenames):
            file_path = current / name
            rel = file_path.relative_to(root)
            if _is_excluded(rel):
                continue
            files[rel.as_posix()] = file_path
    return files


def _remove_empty_dirs(root: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        current = Path(dirpath)
        if current == root or ".git" in current.relative_to(root).parts:
            continue
        if not any(current.iterdir()):
            current.rmdir()


def _compute_build_id(target: Path, rel_paths: list[str]) -> str:
    build_hash = hashlib.sha256()
    for rel_posix in sorted(rel_paths):
        file_path = target / rel_posix
        build_hash.update(rel_posix.encode("utf-8") + b"\0")
        build_hash.update(file_path.read_bytes() + b"\0")
    return build_hash.hexdigest()[:16]


def promote(source: Path, target: Path) -> str:
    source = source.resolve()
    target = target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError("Source and target must be separate repository directories.")

    target.mkdir(parents=True, exist_ok=True)
    source_files = _collect_files(source)
    target_files = _collect_files(target)

    # Copy or update production files incrementally (never touching .git)
    updated = 0
    for rel_posix, src_file in sorted(source_files.items()):
        dest_file = target / rel_posix
        content = src_file.read_bytes()
        existing = dest_file.read_bytes() if dest_file.is_file() else None
        if existing != content:
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            dest_file.write_bytes(content)
            updated += 1

    # Remove stale files in target that are no longer in source
    deleted = 0
    for rel_posix, dest_file in sorted(target_files.items()):
        if rel_posix not in source_files:
            dest_file.unlink()
            deleted += 1

    _remove_empty_dirs(target)

    build_id = _compute_build_id(target, list(source_files.keys()))
    build_id_path = target / "BUILD_ID"
    expected_text = f"{build_id}\n"
    existing_build_id = (
        build_id_path.read_text(encoding="utf-8") if build_id_path.is_file() else None
    )
    if existing_build_id != expected_text:
        build_id_path.write_text(expected_text, encoding="utf-8")

    print(
        f"[promote] Synced production files: updated={updated}, deleted={deleted}, build_id={build_id}"
    )
    return build_id


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: promote_master.py <development-dir> <master-worktree-dir>")
    promote(Path(sys.argv[1]), Path(sys.argv[2]))
