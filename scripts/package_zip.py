"""Package mediscribe-ai into a clean source ZIP excluding venvs, node_modules, caches, and runtime data."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT_ZIP = ROOT.parent / "mediscribe-ai.zip"

EXCLUDE_DIRS = {
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".git",
    "dist",
    "storage",
    ".vite",
}
EXCLUDE_EXTS = {".db", ".sqlite", ".sqlite3", ".pyc", ".log", ".zip"}
EXCLUDE_FILES = {".env"}


def should_skip(path: Path) -> bool:
    rel_parts = set(path.relative_to(ROOT).parts)
    if rel_parts & EXCLUDE_DIRS:
        return True
    if path.name in EXCLUDE_FILES:
        return True
    if path.suffix.lower() in EXCLUDE_EXTS:
        return True
    return False


def main() -> None:
    count = 0
    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(ROOT.rglob("*")):
            if file_path.is_file() and not should_skip(file_path):
                arcname = Path(ROOT.name) / file_path.relative_to(ROOT)
                zf.write(file_path, arcname)
                count += 1
    size_kb = OUT_ZIP.stat().st_size / 1024
    print(f"Created {OUT_ZIP} with {count} files ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
