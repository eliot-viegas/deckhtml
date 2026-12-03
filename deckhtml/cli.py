"""Command line: python -m deckhtml <command> …

  compile  brief.json -o presentation.html   JSON DeckSpec -> standalone HTML
  check    brief.json                        validate the DeckSpec only (no browser)
  validate presentation.html --out qa/run    browser QA (Playwright): technique, geometry, motion, print
  render   presentation.html --out shots     PNG per slide + contact sheet
  components [--json]                        list components, variants and contracts
  gallery  -o examples/html/gallery.html     one slide per component (from contract examples)
  build-examples                             compile every examples/specs/*.json
  build-skill                                regenerate SKILL.md (+ skill/ folder) from skill-src
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .util import SpecError

ROOT = Path(__file__).resolve().parent.parent


def _print_issues(issues, quiet_info=True) -> None:
    for i in issues:
        if quiet_info and i.severity == "info":
            continue
        print(("  " if i.severity != "error" else "! ") + str(i), file=sys.stderr)


def cmd_compile(a) -> int:
    from .compiler import compile_file
    try:
        out, issues = compile_file(Path(a.spec), Path(a.out) if a.out else None, strict_warnings=a.strict)
    except SpecError as e:
        print(f"DeckSpec refusé ({len(e.issues)} problème(s)) :", file=sys.stderr)
        _print_issues(e.issues, quiet_info=False)
        if a.json:
            print(json.dumps([i.as_dict() for i in e.issues], ensure_ascii=False, indent=2))
        return 1
    _print_issues(issues, quiet_info=not a.verbose)
    warn = sum(1 for i in issues if i.severity == "warning")
    print(f"OK {out} ({warn} avertissement(s) / warning(s))")
    return 0


def cmd_check(a) -> int:
    from .compiler import resolve_assets
    from .schema import load
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    issues = resolve_assets(spec, Path(a.spec).parent)
    _, more = load(spec)
    issues += more
    if a.json:
        print(json.dumps([i.as_dict() for i in issues], ensure_ascii=False, indent=2))
    else:
        _print_issues(issues, quiet_info=False)
    errs = sum(1 for i in issues if i.severity == "error")
    print(f"{'FAIL' if errs else 'OK'} : {errs} erreur(s), {sum(1 for i in issues if i.severity == 'warning')} avertissement(s)")
    return 1 if errs else 0


def cmd_components(a) -> int:
    from .components import catalog
    cat = catalog()
    if a.json:
        print(json.dumps(cat, ensure_ascii=False, indent=2))
        return 0
    for c in cat:
        star = "P0" if c["p0"] else "  "
        print(f"{star} {c['name']:<16} {', '.join(c['variants']):<34} {c['family']}")
    print(f"{len(cat)} composants, {sum(len(c['variants']) for c in cat)} variantes.")
    return 0


def demo_png(w: int = 480, h: int = 270) -> str:
    """Generate a small gradient PNG (stdlib only) so the gallery can show the image component."""
    import base64
    import struct
    import zlib
    rows = b""
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            t = x / w
            row += bytes((int(225 - 120 * t), int(10 + 60 * (y / h)), int(30 + 90 * t)))
        rows += bytes(row)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def gallery_spec(lang: str = "fr", colors: str = "#E10A1E, noir, #F7F7F5", style: str = "consulting") -> dict:
    from .components import catalog
    slides = [{"id": "g00", "layout": "cover", "title": "DeckHTML — **bibliothèque** de composants",
               "lead": "Chaque diapositive est rendue depuis l'exemple de contrat du composant.", "notes": "Galerie.",
               "visual": {"component": "waffle", "data": {"total": 120, "categories": [{"label": "P0", "value": 48}], "restLabel": "Autres",
                                                           "headline": {"value": 22, "label": "composants réellement codés"}}}, "dataStatus": "illustrative"}]
    for i, c in enumerate(catalog()):
        example = dict(c["example"])
        if c["name"] == "image":
            example["src"] = demo_png()
        for v in c["variants"]:
            slides.append({"id": f"g{i:02d}{v[:6].replace('-', '')}", "layout": "content", "section": c["family"][:22],
                           "title": f"**{c['name']}** · {v}", "notes": c["doc"], "dataStatus": "illustrative",
                           "sourceIds": ["demo"] if c["name"] == "quote" else [],
                           "blocks": [{"component": c["name"], "variant": v, "data": example,
                                       "card": "card" if c["name"] in ("waffle", "bars", "line", "crossval", "erd") else "none"}]})
    return {"schemaVersion": "1.0", "meta": {"title": "DeckHTML — galerie des composants", "language": lang},
            "theme": {"colors": colors, "style": style}, "options": {"tracker": False}, "slides": slides,
            "sources": [{"id": "demo", "label": "Exemple fictif de la galerie", "kind": "illustrative"}]}


def cmd_gallery(a) -> int:
    from .compiler import compile_spec
    html, issues = compile_spec(gallery_spec(a.lang, a.colors, a.style))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    _print_issues(issues)
    print(f"OK {out}")
    return 0


def cmd_build_examples(a) -> int:
    from .compiler import compile_file
    src = ROOT / "examples" / "specs"
    dst = ROOT / "examples" / "html"
    rc = 0
    for f in sorted(src.glob("*.json")):
        try:
            out, issues = compile_file(f, dst / (f.stem + ".html"))
            warn = [i for i in issues if i.severity == "warning"]
            print(f"OK   {f.name} -> {out.relative_to(ROOT)} ({len(warn)} avertissement(s))")
            _print_issues(warn)
        except SpecError as e:
            rc = 1
            print(f"FAIL {f.name}")
            _print_issues(e.issues, quiet_info=False)
    for name, lang, colors, style in (("gallery.html", "fr", "#E10A1E, noir, #F7F7F5", "consulting"),
                                      ("gallery-stress-en-yellow.html", "en", "jaune", "academic")):
        a.out, a.lang, a.colors, a.style = str(dst / name), lang, colors, style
        cmd_gallery(a)
    return rc


def cmd_validate(a) -> int:
    from .qa.validate import run
    return run(Path(a.file), Path(a.out), browser=a.browser, expected=a.expected, executable=a.executable,
               quick=a.quick, screenshots=not a.no_shots)


def cmd_render(a) -> int:
    from .qa.render import render
    render(Path(a.file), Path(a.out), browser=a.browser, sheet=True)
    return 0


def cmd_new(a) -> int:
    """Write a small valid starter DeckSpec to edit."""
    from .skillbuild import RECIPE_SPEC
    spec = json.loads(json.dumps(RECIPE_SPEC))
    spec["meta"]["title"] = "Ma présentation"
    out = Path(a.out)
    out.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK {out} — modifiez-le puis : python deckhtml.py compile {out} -o presentation.html")
    return 0


def cmd_build_skill(a) -> int:
    from .skillbuild import build
    return build(ROOT)


def main(argv=None) -> int:
    prog = "python deckhtml.py" if sys.argv and sys.argv[0].endswith("deckhtml.py") else "python -m deckhtml"
    p = argparse.ArgumentParser(prog=prog, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"DeckHTML {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compile")
    c.add_argument("spec")
    c.add_argument("-o", "--out")
    c.add_argument("--strict", action="store_true", help="échouer aussi sur les avertissements")
    c.add_argument("--json", action="store_true")
    c.add_argument("-v", "--verbose", action="store_true")
    c.set_defaults(fn=cmd_compile)
    c = sub.add_parser("check")
    c.add_argument("spec")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_check)
    c = sub.add_parser("components")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_components)
    c = sub.add_parser("gallery")
    c.add_argument("-o", "--out", default=str(ROOT / "examples" / "html" / "gallery.html"))
    c.add_argument("--lang", default="fr")
    c.add_argument("--colors", default="#E10A1E, noir, #F7F7F5")
    c.add_argument("--style", default="consulting")
    c.set_defaults(fn=cmd_gallery)
    c = sub.add_parser("build-examples")
    c.set_defaults(fn=cmd_build_examples)
    c = sub.add_parser("validate")
    c.add_argument("file")
    c.add_argument("--out", default="qa/run")
    c.add_argument("--browser", choices=["chromium", "firefox", "webkit"], default="chromium")
    c.add_argument("--expected", type=int)
    c.add_argument("--executable")
    c.add_argument("--quick", action="store_true", help="sans stress polices ni formats multiples")
    c.add_argument("--no-shots", action="store_true")
    c.set_defaults(fn=cmd_validate)
    c = sub.add_parser("render")
    c.add_argument("file")
    c.add_argument("--out", default="qa/shots")
    c.add_argument("--browser", choices=["chromium", "firefox", "webkit"], default="chromium")
    c.set_defaults(fn=cmd_render)
    c = sub.add_parser("new")
    c.add_argument("-o", "--out", default="brief.json")
    c.set_defaults(fn=cmd_new)
    c = sub.add_parser("build-skill")
    c.set_defaults(fn=cmd_build_skill)
    a = p.parse_args(argv)
    return a.fn(a)
