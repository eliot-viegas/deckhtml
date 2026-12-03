"""Mode B proof: rebuild a deck ONLY from SKILL.md (shell + recipes), then validate it in a browser.

Usage: python scripts/check_standalone_skill.py [--out qa-reports/standalone]
Exit code = validator exit code.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def assemble(skill_text: str) -> str:
    blocks = re.findall(r"```html\n(.*?)\n```", skill_text, re.S)
    shell = next(b for b in blocks if "<!-- DECK_SLIDES -->" in b)
    slides = [b for b in blocks if b.lstrip().startswith("<section class=\"slide")]
    if not slides:
        raise SystemExit("no recipe found in SKILL.md")
    slides[0] = slides[0].replace('class="slide', 'class="slide active', 1)
    return re.sub(r"<!-- DECK_SLIDES -->.*?<!-- END_DECK_SLIDES -->",
                  lambda m: "<!-- DECK_SLIDES -->\n" + "\n".join(slides) + "\n<!-- END_DECK_SLIDES -->", shell, flags=re.S)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=str(ROOT / "qa-reports" / "standalone"))
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    html = assemble((ROOT / "SKILL.md").read_text(encoding="utf-8"))
    f = out / "standalone-from-skill.html"
    f.write_text(html, encoding="utf-8")
    from deckhtml.qa.validate import run
    sys.exit(run(f, out / "qa", quick=True, screenshots=True))
