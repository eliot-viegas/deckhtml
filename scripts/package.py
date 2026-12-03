"""Build the distributables in dist/:
  DeckHTML-kit-<v>.zip     for everyone: START HERE, SKILL.md, deckhtml.py, Studio, examples, integrations
  deckhtml-skill.zip       skill folder for Claude.ai "upload skill" and coding agents
  DeckHTML-source-<v>.zip  full source for developers
Excludes private references, virtualenvs, caches, raw QA screenshots and secrets."""
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from deckhtml import __version__  # noqa: E402

V = __version__
EXCLUDE_PARTS = {"__pycache__", ".venv", "private", ".DS_Store", "dist", "browsers", "standalone"}
EXCLUDE_SUFFIX = {".pyc", ".env", ".pem", ".key"}


def ok(rel: Path) -> bool:
    return not (set(rel.parts) & EXCLUDE_PARTS) and rel.suffix not in EXCLUDE_SUFFIX and \
        not any(s in rel.name.lower() for s in ("reference-privee", "secret", "credential"))


def zip_dir(src: Path, out: Path, prefix: str) -> int:
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in src.rglob("*") if p.is_file()):
            rel = f.relative_to(src)
            if ok(rel):
                z.write(f, f"{prefix}/{rel.as_posix()}" if prefix else rel.as_posix())
                n += 1
    return n


def main() -> int:
    dist = ROOT / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir()
    # 1. skill folder zip (Claude.ai upload expects a folder containing SKILL.md)
    n_skill = zip_dir(ROOT / "skill" / "deckhtml", dist / "deckhtml-skill.zip", "deckhtml")
    # 2. user kit
    kit = dist / "DeckHTML"
    (kit / "exemples").mkdir(parents=True)
    for f in ["SKILL.md", "deckhtml.py", "deckhtml-studio.html", "LICENSE"]:
        shutil.copy(ROOT / f, kit / f)
    for f in (ROOT / "kit").rglob("*"):
        if f.is_file():
            t = kit / f.relative_to(ROOT / "kit")
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, t)
    for name in ["00-brief-minimal-banques", "01-analytics-decrochage", "02-process-parcel", "05-pitch-tandem", "06-qualitatif-droit-oubli"]:
        shutil.copy(ROOT / "examples" / "html" / f"{name}.html", kit / "exemples" / f"{name}.html")
    shutil.copy(dist / "deckhtml-skill.zip", kit / "deckhtml-skill.zip")
    n_kit = zip_dir(kit, dist / f"DeckHTML-kit-{V}.zip", "DeckHTML")
    # 3. source
    src_items = ["README.md", "CHANGELOG.md", "LIMITS.md", "BENCHMARK.md", "LICENSE", "SKILL.md", "deckhtml.py",
                 "deckhtml-studio.html", "pyproject.toml", "requirements-dev.txt", ".gitignore", ".github", "deckhtml",
                 "skill", "skill-src", "schemas", "examples", "tests", "scripts", "docs", "kit", "qa-reports/QA-REPORT.md"]
    n_src = 0
    with zipfile.ZipFile(dist / f"DeckHTML-source-{V}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for item in src_items:
            p = ROOT / item
            for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
                rel = f.relative_to(ROOT)
                if ok(rel):
                    z.write(f, f"DeckHTML-{V}/{rel.as_posix()}")
                    n_src += 1
    for f in sorted(dist.glob("*.zip")):
        print(f"OK dist/{f.name} ({f.stat().st_size // 1024} KB)")
    print(f"   kit: {n_kit} files · skill: {n_skill} files · source: {n_src} files · unzipped kit: dist/DeckHTML/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
