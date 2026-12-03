"""DeckSpec (JSON) -> standalone HTML. Deterministic: same input + same version = same bytes."""
from __future__ import annotations

import base64
import json
import mimetypes
import re
from pathlib import Path

from . import __version__
from .layouts import DeckCtx, render_slide
from .schema import load
from .theme import build_theme
from .util import Issue, SpecError, esc, plain

RUNTIME = Path(__file__).parent / "runtime"
MAX_ASSET = 3_000_000

UI = {
    "fr": dict(UI_CONTROLS="Commandes", UI_PREV="Précédent", UI_NEXT="Suivant", UI_OVERVIEW="Sommaire", UI_NOTES="Notes",
               UI_FULL="Plein écran", UI_HIDE="Masquer les commandes", UI_SHOW="Afficher les commandes", UI_CLOSE="Fermer",
               MSG_FULL="Plein écran indisponible : utilisez celui du navigateur.",
               MSG_NOJS="Activez JavaScript pour naviguer. L'impression (PDF) affiche toutes les diapositives."),
    "en": dict(UI_CONTROLS="Controls", UI_PREV="Previous", UI_NEXT="Next", UI_OVERVIEW="Overview", UI_NOTES="Notes",
               UI_FULL="Fullscreen", UI_HIDE="Hide controls", UI_SHOW="Show controls", UI_CLOSE="Close",
               MSG_FULL="Fullscreen unavailable: use the browser's own fullscreen.",
               MSG_NOJS="Enable JavaScript to navigate. Printing (PDF) shows every slide."),
}


def minify_css(css: str) -> str:
    """Conservative CSS minifier: comments, indentation, blank lines, spaces around { } ; ,"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    lines = [ln.strip() for ln in css.splitlines() if ln.strip()]
    out = "\n".join(lines)
    out = re.sub(r"\s*([{};])\s*", r"\1", out)
    return out.replace(";}", "}")


def minify_js(js: str) -> str:
    """Conservative JS minifier: block comments, indentation and blank lines only (newlines kept for ASI)."""
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return "\n".join(ln.strip() for ln in js.splitlines() if ln.strip())


def runtime_files() -> dict[str, str]:
    """Runtime exactly as embedded in every deck and in SKILL.md (minified from deckhtml/runtime/)."""
    raw = {k: (RUNTIME / f).read_text(encoding="utf-8") for k, f in
           (("css", "engine.css"), ("js", "engine.js"), ("shell", "shell.html"))}
    raw["css"] = minify_css(raw["css"])
    raw["js"] = minify_js(raw["js"])
    return raw


def resolve_assets(spec: dict, base_dir: Path | None) -> list[Issue]:
    """Replace ``file:relative/path`` image sources by data URIs, refusing path traversal."""
    issues: list[Issue] = []
    if base_dir is None:
        return issues
    base = base_dir.resolve()

    def visit(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "src" and isinstance(v, str) and v.startswith("file:"):
                    rel = v[5:]
                    target = (base / rel).resolve()
                    if base not in target.parents and target != base:
                        issues.append(Issue("error", "security", f"Chemin hors du dossier du brief refusé : {rel}", f"{path}.src"))
                        continue
                    if not target.is_file():
                        issues.append(Issue("error", "missing", f"Fichier introuvable : {rel}", f"{path}.src"))
                        continue
                    if target.stat().st_size > MAX_ASSET:
                        issues.append(Issue("error", "size", f"Fichier > 3 Mo : {rel}", f"{path}.src"))
                        continue
                    mime = mimetypes.guess_type(target.name)[0] or ""
                    if mime not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
                        issues.append(Issue("error", "security", f"Type de fichier non autorisé : {mime or target.suffix}", f"{path}.src"))
                        continue
                    obj[k] = f"data:{mime};base64," + base64.b64encode(target.read_bytes()).decode("ascii")
                else:
                    visit(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                visit(v, f"{path}[{i}]")
    visit(spec, "$")
    return issues


def render_shell(lang: str, title: str, style: str, theme_css: str, slides_html: str) -> str:
    """The official document around the slides: runtime CSS/JS, presenter controls, localised UI."""
    rt = runtime_files()
    ui = UI["fr" if lang.lower().startswith("fr") else "en"]
    out = rt["shell"]
    reps = {"%%LANG%%": esc(lang), "%%VERSION%%": __version__, "%%TITLE%%": esc(title), "%%STYLE%%": style,
            "%%THEME_CSS%%": theme_css, "%%ENGINE_CSS%%": rt["css"], "%%ENGINE_JS%%": rt["js"], "%%SLIDES%%": slides_html}
    reps.update({f"%%{k}%%": esc(v) for k, v in ui.items()})
    for k, v in reps.items():
        out = out.replace(k, v)
    return out


def compile_spec(spec: dict, *, base_dir: Path | None = None, strict_warnings: bool = False) -> tuple[str, list[Issue]]:
    """Compile a DeckSpec dict. Raises SpecError on blocking errors; returns (html, diagnostics)."""
    pre = resolve_assets(spec, base_dir)
    norm, issues = load(spec)
    issues = pre + issues
    errors = [i for i in issues if i.severity == "error"]
    if errors or (strict_warnings and any(i.severity == "warning" for i in issues)):
        raise SpecError(errors or issues)
    meta = norm["meta"]
    lang = meta["language"]
    theme = build_theme(norm.get("theme"), language=lang)
    issues += theme.report
    sections: list[str] = []
    for sl in norm["slides"]:
        s = sl.get("section")
        if s and s not in sections:
            sections.append(s)
    slides = list(norm["slides"])
    if (norm.get("options") or {}).get("referencesSlide") and norm.get("sources") and not any(s.get("layout") == "references" for s in slides):
        notes = "Sources citées dans la présentation." if lang.startswith("fr") else "Sources cited in this presentation."
        slides.append({"id": "references", "layout": "references", "notes": notes, "section": slides[-1].get("section")})
    deck = DeckCtx(spec=norm, theme=theme, lang=lang, sections=sections,
                   sources={s["id"]: s for s in norm.get("sources", []) or []}, issues=issues, total=len(slides))
    rendered = []
    for i, sl in enumerate(slides):
        html = render_slide(sl, deck, i + 1)
        if i == 0:
            html = html.replace('class="slide', 'class="slide active', 1)
        rendered.append(html)
    out = render_shell(lang, plain(meta["title"]), theme.style, theme.css_vars() + _letterbox(theme), "\n".join(rendered))
    tr = (norm.get("options") or {}).get("transition")
    if tr in ("fade", "slide", "zoom", "rise", "none"):
        out = out.replace('<body class="g-', f'<body data-transition="{tr}" class="g-', 1)
    leftovers = sorted(set(re.findall(r"%%[A-Z_]{3,20}%%", out)))
    if leftovers:
        raise SpecError([Issue("error", "build", f"Marqueurs de build non remplacés : {leftovers}", "$")])
    return out, issues


def _letterbox(theme) -> str:
    return f":root{{--letterbox:{'#08090b' if theme.mode == 'light' else '#000'}}}"


def compile_file(src: Path, out: Path | None = None, **kw) -> tuple[Path, list[Issue]]:
    spec = json.loads(Path(src).read_text(encoding="utf-8"))
    html, issues = compile_spec(spec, base_dir=Path(src).parent, **kw)
    out = out or Path(src).with_suffix(".html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out, issues
