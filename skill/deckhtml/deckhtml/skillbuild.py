"""Build SKILL.md (standalone) and skill/deckhtml/ (agent folder) from one source.

The runtime, catalog, JSON Schema and recipes are injected from the code so the Markdown can never drift:
recipes are real compiler output, the runtime is the exact content of deckhtml/runtime/.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from . import __version__
from .compiler import compile_spec
from .components import REGISTRY, catalog
from .schema import CARD_STYLES, DATA_STATUS, LAYOUTS, SOURCE_KINDS

REQUIRED = {
    "bars": ["labels", "values"], "compare": ["metrics", "models"], "line": ["x", "series"],
    "waterfall": ["start", "steps"], "funnel": ["stages"], "waffle": ["total", "categories"],
    "confusion": [], "crossval": ["k"], "flow": ["nodes"], "erd": ["entities"], "timeline": ["events"],
    "matrix2x2": ["x", "y"], "concept": ["items"], "gantt": ["tasks"], "stepper": ["steps"], "kpis": ["items"],
    "insight": [], "cards": ["items"], "points": ["items"], "text": [], "quote": ["text", "author"],
    "table": ["columns", "rows"], "recommendations": ["items"], "device": ["screen"], "image": ["src", "alt", "credit"],
    "svg": ["svg", "alt"],
}

SPEC_EXAMPLE = {
    "schemaVersion": "1.0",
    "meta": {"title": "La transformation numérique des banques européennes", "language": "fr", "context": "Exposé de Master"},
    "theme": {"colors": "bleu nuit et blanc", "style": "consulting"},
    "sources": [{"id": "s1", "kind": "report", "label": "Rapport cité par l'utilisateur", "year": 2025}],
    "slides": [
        {"id": "cover", "layout": "cover", "title": "Les banques **réinventent** l'agence", "lead": "…", "notes": "…",
         "visual": {"component": "device", "variant": "phone", "data": {"screen": {"title": "…", "items": []}}}},
        {"id": "kpi", "layout": "content", "section": "Contexte", "title": "…", "sourceIds": ["s1"], "notes": "…",
         "arrange": "column", "rows": [1, 1.2],
         "blocks": [{"component": "kpis", "data": {"items": [{"value": 42, "unit": "%", "label": "…"}]}},
                    {"component": "cards", "variant": "top", "data": {"items": [{"eyebrow": "…", "title": "…", "text": "…"}]}}]},
        {"id": "evidence", "layout": "content", "section": "Analyse", "title": "…", "dataStatus": "illustrative", "notes": "…",
         "columns": [3, 2],
         "blocks": [{"component": "bars", "card": "card", "data": {"labels": ["A", "B"], "values": [60, 42], "unit": "min", "highlight": 1}},
                    {"component": "insight", "card": "dark", "data": {"items": [{"value": -30, "unit": "%", "label": "…", "text": "…"}]}}]},
        {"id": "end", "layout": "closing", "title": "Questions **?**", "notes": "…"}]}

RECIPE_SPEC = {
    "schemaVersion": "1.0", "meta": {"title": "Recettes", "language": "fr", "context": "Contexte · pilule"},
    "theme": {"colors": "#E10A1E, noir, #F7F7F5"},
    "sources": [{"id": "x", "kind": "illustrative", "label": "Données illustratives"}],
    "slides": [
        {"id": "r1", "layout": "cover", "kicker": "Surtitre", "title": "Titre de **couverture** en deux lignes", "lead": "Une phrase qui pose la question.",
         "authorsLabel": "Équipe", "authors": ["A. Nom", "B. Nom"], "dataStatus": "illustrative", "sourceIds": ["x"], "notes": "Notes.",
         "visual": {"component": "waffle", "card": "card", "data": {"total": 40, "categories": [{"label": "Partis", "value": 11, "color": "accent"}, {"label": "Restés", "value": 29}],
                                                                    "headline": {"value": 27.5, "decimals": 1, "unit": "%", "label": "de la population"}}}},
        {"id": "r2", "layout": "content", "section": "Contexte", "title": "Titre-message avec **mot clé** en accent", "dataStatus": "illustrative", "sourceIds": ["x"],
         "notes": "Notes.", "arrange": "column", "rows": [1, 1.15],
         "blocks": [{"component": "kpis", "data": {"items": [{"value": 18, "unit": "%", "label": "indicateur principal", "tone": "accent"}, {"value": 1200, "label": "deuxième mesure"}, {"value": 10, "unit": "M€", "label": "objectif", "kind": "target"}]}},
                    {"component": "cards", "variant": "top", "data": {"items": [{"eyebrow": "La question", "title": "Une carte", "text": "Texte court."}, {"eyebrow": "La méthode", "title": "Une carte", "text": "Texte court."}, {"eyebrow": "La valeur", "title": "Une carte", "text": "Texte court."}]}}]},
        {"id": "r3", "layout": "content", "section": "Analyse", "title": "Preuve à gauche, **interprétation** à droite", "dataStatus": "illustrative", "sourceIds": ["x"],
         "notes": "Notes.", "columns": [3, 2],
         "blocks": [{"component": "bars", "card": "card", "title": "Titre du graphique", "data": {"labels": ["Sans outil", "Avec outil"], "values": [60, 42], "unit": "min", "highlight": 1}},
                    {"component": "insight", "card": "dark", "data": {"items": [{"value": -30, "unit": "%", "label": "écart relatif", "text": "(42 − 60) / 60"}]}}]},
        {"id": "r4", "layout": "content", "section": "Analyse", "title": "Matrice de confusion **calculée**", "dataStatus": "illustrative", "sourceIds": ["x"], "notes": "Notes.",
         "columns": [2, 1], "blocks": [{"component": "confusion", "card": "card", "data": {"labels": ["Reste", "Part"], "tn": 90, "fp": 20, "fn": 10, "tp": 80}},
                                      {"component": "points", "data": {"items": [{"title": "Point 1", "text": "Explication."}, {"title": "Point 2", "text": "Explication."}]}}]},
        {"id": "r5", "layout": "content", "section": "Système", "title": "Un **flux** entre systèmes", "dataStatus": "conceptual", "notes": "Notes.",
         "blocks": [{"component": "flow", "data": {"nodes": [{"id": "u", "label": "Utilisateur", "kind": "actor", "col": 0, "row": 0}, {"id": "a", "label": "Application", "kind": "core", "col": 1, "row": 0},
                                                             {"id": "d", "label": "Base", "kind": "store", "col": 2, "row": 0}],
                                                   "edges": [{"from": "u", "to": "a", "emphasis": True}, {"from": "a", "to": "d", "label": "écrit"}]}}]},
        {"id": "r6", "layout": "content", "section": "Système", "title": "Un **tableau** analytique", "dataStatus": "conceptual", "notes": "Notes.",
         "blocks": [{"component": "table", "data": {"numbered": True, "columns": [{"label": "Étape"}, {"label": "Données"}, {"label": "Usage", "style": "muted"}],
                                                    "rows": [["Connexion", "identifiant, horodatage", "Sécuriser"], ["Paiement", "montant, moyen", "Encaisser"]]}}]},
        {"id": "r7", "layout": "content", "section": "Actions", "title": "Trois **actions**", "notes": "Notes.",
         "blocks": [{"component": "recommendations", "data": {"items": [{"action": "Action 1", "why": "Justification.", "metric": "Indicateur"}, {"action": "Action 2", "why": "Justification.", "metric": "Indicateur"}, {"action": "Action 3", "why": "Justification.", "metric": "Indicateur"}]}}]},
        {"id": "r9", "layout": "content", "section": "Histoire", "title": "Une **frise** sans chiffres", "notes": "Notes.",
         "blocks": [{"component": "timeline", "data": {"events": [{"date": "1978", "title": "Première loi", "text": "Explication courte"},
                                                                  {"date": "2014", "title": "Tournant", "text": "Explication courte", "emphasis": True},
                                                                  {"date": "2018", "title": "Application", "text": "Explication courte"}]}}]},
        {"id": "r10", "layout": "content", "section": "Notions", "title": "Un **schéma conceptuel** et ses explications", "notes": "Notes.",
         "columns": [1.1, 1], "blocks": [{"component": "concept", "variant": "hub", "data": {"center": "Notion centrale", "items": [{"title": "Dimension 1", "text": "précision"}, {"title": "Dimension 2", "text": "précision"}, {"title": "Dimension 3", "text": "précision"}, {"title": "Dimension 4", "text": "précision"}]}},
                                         {"component": "points", "data": {"items": [{"title": "Idée 1", "text": "Explication."}, {"title": "Idée 2", "text": "Explication."}]}}]},
        {"id": "r11", "layout": "content", "section": "Options", "title": "Une **matrice 2×2** qualitative", "notes": "Notes.",
         "columns": [1.45, 1], "blocks": [{"component": "matrix2x2", "card": "card", "data": {"x": {"label": "Effort", "low": "faible", "high": "élevé"}, "y": {"label": "Impact", "low": "faible", "high": "fort"}, "highlight": "tl",
                                                                                         "quadrants": [{"title": "Gains rapides"}, {"title": "Projets"}, {"title": "Compléments"}, {"title": "À éviter"}],
                                                                                         "items": [{"label": "Option A", "quadrant": "tl", "emphasis": True}, {"label": "Option B", "quadrant": "tr"}]}},
                                         {"component": "insight", "card": "dark", "data": {"items": [{"label": "Lecture", "text": "Une phrase d'interprétation."}]}}]},
        {"id": "r12", "layout": "statement", "section": "Thèse", "kicker": "Surtitre", "title": "Une **déclaration forte** et ses cartes", "notes": "Notes.",
         "blocks": [{"component": "cards", "variant": "top", "data": {"items": [{"eyebrow": "Un", "title": "Carte", "text": "Texte court."}, {"eyebrow": "Deux", "title": "Carte", "text": "Texte court."}]}}]},
        {"id": "r13", "layout": "content", "section": "Histoire", "title": "Une **chronologie verticale** et sa lecture", "notes": "Notes.", "columns": [3, 2],
         "blocks": [{"component": "timeline", "variant": "vertical", "data": {"events": [{"date": "1990", "title": "Origine", "text": "Une phrase qui explique l'événement"}, {"date": "2005", "title": "Tournant", "text": "Une phrase qui explique l'événement", "emphasis": True},
                                                                                   {"date": "2016", "title": "Généralisation", "text": "Une phrase qui explique l'événement"}, {"date": "2024", "title": "Aujourd'hui", "text": "Une phrase qui explique l'événement"}]}},
                    {"component": "insight", "card": "dark", "data": {"items": [{"label": "Ce qui change", "text": "Une phrase d'interprétation qui relie les dates entre elles."},
                                                                                {"label": "Ce qui reste", "text": "Une phrase sur ce qui n'a pas bougé, ou sur la limite de la frise."}]}}]},
        {"id": "r14", "layout": "content", "section": "Avant / après", "title": "**Avant / après** : ce que la démarche change", "notes": "Notes.", "arrange": "column", "rows": [0.42, 1],
         "blocks": [{"component": "stepper", "data": {"steps": ["Constat", "Diagnostic", "Action", "Suivi"], "highlight": [2]}},
                    {"component": "cards", "variant": "dark-last", "data": {"items": [{"eyebrow": "Avant", "title": "La situation de départ", "list": ["Premier constat", "Deuxième constat", "Troisième constat"]},
                                                                                     {"eyebrow": "Après", "title": "La situation visée", "list": ["Premier effet attendu", "Deuxième effet attendu", "Troisième effet attendu"]}]}}]},
        {"id": "r15", "layout": "content", "section": "Méthode", "title": "Un **tableau annoté** : la grille et ses limites", "notes": "Notes.", "columns": [3, 2],
         "blocks": [{"component": "table", "data": {"columns": [{"label": "Dimension", "style": "strong"}, {"label": "Mesure"}, {"label": "Limite", "style": "muted"}],
                                                    "rows": [["Usage", "Journal d'activité", "Contexte non observé"], ["Sommeil", "Heures déclarées", "Approximation"], ["Qualité", "Fatigue au réveil", "Subjectif"], ["Contexte", "Stress, horaires", "Facteurs cachés"]]}},
                    {"component": "points", "data": {"items": [{"title": "Lire une ligne", "text": "Ce que la mesure permet de dire."}, {"title": "Lire la limite", "text": "Ce qu'elle ne permet pas de conclure."}]}}]},
        {"id": "r8", "layout": "closing", "kicker": "Merci", "title": "Questions **?**", "authors": ["A. Nom", "B. Nom"], "notes": "Notes."}]}

RECIPE_TITLES = {
    "r1": "Cover — split, population motif in a card (reuse it changed on the closing slide)",
    "r2": "KPI strip over three accent-top cards",
    "r3": "Evidence 60/40 — bar chart card + dark insight card",
    "r4": "Model evaluation — confusion matrix with recomputed metrics + numbered points",
    "r5": "System flow — actor, core system, data store, labelled connectors",
    "r6": "Analytical table with numbered badges",
    "r7": "Recommendations — numbered accent-top cards with KPI footers",
    "r8": "Closing — typographic",
    "r9": "Qualitative timeline (no figures needed)",
    "r10": "Concept hub + explanation points (qualitative subjects)",
    "r11": "Qualitative 2×2 matrix + dark reading card",
    "r12": "Statement slide: large claim on top, cards underneath (fills the canvas with little text)",
    "r13": "Vertical chronology (qualitative, no figures) + dark reading card",
    "r14": "Before / after — process stepper on top, two contrasted cards (qualitative change, no invented figures)",
    "r15": "Annotated table — grid of measures with its limits + reading points",
}


def json_schema() -> dict:
    comp_defs = {}
    for name in REGISTRY:
        comp_defs[name] = {"type": "object", "required": REQUIRED.get(name, []),
                           "description": REGISTRY[name].spec.doc}
    block_variants = []
    for name, c in REGISTRY.items():
        block_variants.append({"if": {"properties": {"component": {"const": name}}},
                               "then": {"properties": {"variant": {"enum": c.spec.variants},
                                                       "data": {"$ref": f"#/$defs/data_{name}"}}}})
    text = {"type": "string", "not": {"pattern": "<\\s*[A-Za-z/!?]"}}
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://deckhtml.local/schemas/deck.schema.json",
        "title": "DeckHTML DeckSpec",
        "description": "Structure of a DeckHTML presentation. Semantic rules (cardinalities, references, evidence) are enforced by `python -m deckhtml check`.",
        "type": "object", "required": ["schemaVersion", "meta", "slides"],
        "properties": {
            "schemaVersion": {"type": "string", "pattern": "^1\\."},
            "meta": {"type": "object", "required": ["title", "language"], "properties": {
                "title": text, "language": {"type": "string", "pattern": "^[a-z]{2}(-[A-Z]{2})?$"}, "subtitle": text,
                "authors": {"type": "array", "items": text}, "audience": text, "durationMinutes": {"type": "number", "minimum": 1},
                "context": text}},
            "theme": {"type": "object", "properties": {
                "colors": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
                "style": {"enum": ["consulting", "academic", "technical", "product", "finance", "editorial"]},
                "mode": {"enum": ["light", "dark"]}, "font": {"enum": ["sans", "serif"]}}},
            "options": {"type": "object", "properties": {"referencesSlide": {"type": "boolean"}, "tracker": {"type": "boolean"},
                                                         "transition": {"enum": ["fade", "slide", "zoom", "rise", "none"]}}},
            "sources": {"type": "array", "items": {"type": "object", "required": ["id", "label"], "properties": {
                "id": {"type": "string"}, "label": text, "kind": {"enum": sorted(SOURCE_KINDS)},
                "url": {"type": "string", "pattern": "^https?://"}, "year": {"type": ["integer", "string"]},
                "publisher": text, "page": {"type": ["integer", "string"]}}}},
            "slides": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/slide"}}},
        "$defs": {
            "slide": {"type": "object", "required": ["id", "layout", "notes"], "properties": {
                "id": {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_-]{0,40}$"}, "layout": {"enum": sorted(LAYOUTS)},
                "title": text, "notes": {"type": "string", "minLength": 1}, "section": text, "kicker": text, "subtitle": text,
                "lead": text, "tone": {"enum": ["light", "dark", "accent"]}, "variant": {"enum": ["split", "hero", "editorial", "center"]},
                "sourceIds": {"type": "array", "items": {"type": "string"}}, "dataStatus": {"enum": sorted(DATA_STATUS)},
                "columns": {"oneOf": [{"type": "string", "pattern": "^\\d+(\\.\\d+)?(/\\d+(\\.\\d+)?)+$"}, {"type": "array", "items": {"type": "number", "exclusiveMinimum": 0}}]},
                "rows": {"type": "array", "items": {"type": "number", "exclusiveMinimum": 0}}, "arrange": {"enum": ["row", "column"]},
                "blocks": {"type": "array", "items": {"$ref": "#/$defs/block"}}, "visual": {"$ref": "#/$defs/block"},
                "authors": {"type": "array", "items": text}, "authorsLabel": text, "footnote": text, "context": text,
                "transition": {"enum": ["fade", "slide", "zoom", "rise", "none"]}}},
            "block": {"type": "object", "required": ["component"], "properties": {
                "component": {"enum": sorted(REGISTRY) + ["group"]}, "variant": {"type": "string"}, "data": {"type": "object"},
                "card": {"enum": sorted(CARD_STYLES)}, "title": text, "meta": text, "direction": {"enum": ["row", "column"]},
                "weights": {"type": "array", "items": {"type": "number"}}, "items": {"type": "array", "items": {"$ref": "#/$defs/block"}}},
                "allOf": block_variants},
            **{f"data_{k}": v for k, v in comp_defs.items()}}}
    return schema


def _catalog_md() -> str:
    lines = []
    for c in catalog():
        ex = json.dumps(c["example"], ensure_ascii=False, separators=(",", ":"))
        if len(ex) > 420:
            ex = ex[:400] + "…"
        star = " **P0**" if c["p0"] else ""
        from .components.fields import DEVICE_ITEMS, FIELDS
        flds = "; ".join(f"`{k}` {t}{(' — ' + d) if d else ''}" for k, (t, d) in FIELDS.get(c["name"], {}).items())
        extra = f"\n  Screen items: {DEVICE_ITEMS}" if c["name"] == "device" else ""
        lines.append(f"- **`{c['name']}`**{star} · variants: {', '.join(c['variants'])} — {c['doc']}\n  Fields (* required): {flds}{extra}\n  Example: `{ex}`")
    return "\n".join(lines)


def _recipes_md() -> tuple[str, str]:
    html, _ = compile_spec(json.loads(json.dumps(RECIPE_SPEC)))
    sections = re.findall(r'(<section class="slide[^"]*" id="(r\d+)".*?</section>)', html, re.S)
    parts = []
    for sec, sid in sections:
        sec = sec.replace('class="slide active', 'class="slide', 1)
        parts.append(f"\n### {RECIPE_TITLES[sid]}\n```html\n{sec}\n```")
    shell = re.sub(r"<!-- DECK_SLIDES -->.*<!-- END_DECK_SLIDES -->",
                   "<!-- DECK_SLIDES -->\n<!-- paste your <section class=\"slide\">…</section> elements here; give the first one class=\"slide active\" -->\n<!-- END_DECK_SLIDES -->",
                   html, flags=re.S)
    shell = shell.replace("<title>Recettes</title>", "<title>PRESENTATION TITLE</title>").replace(
        'aria-label="Recettes"', 'aria-label="PRESENTATION TITLE"').replace(
        '<body class="g-consulting">', '<!-- style grammar: g-consulting | g-academic | g-technical | g-product | g-finance | g-editorial -->\n<body class="g-consulting">')
    return "".join(parts), shell


def render_skill(root: Path) -> str:
    tpl = (root / "skill-src" / "SKILL.template.md").read_text(encoding="utf-8")
    recipes, shell = _recipes_md()
    out = (tpl.replace("{{VERSION}}", __version__)
              .replace("{{SPEC_EXAMPLE}}", json.dumps(SPEC_EXAMPLE, ensure_ascii=False, indent=1))
              .replace("{{CATALOG}}", _catalog_md())
              .replace("{{SHELL}}", shell)
              .replace("{{RECIPES}}", recipes))
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        raise RuntimeError(f"unreplaced skill placeholders: {left}")
    return out


ONEFILE_TEMPLATE = '''#!/usr/bin/env python3
"""DeckHTML %(version)s — compilateur en un seul fichier / single-file compiler.

Aucune installation : Python 3.9+ suffit (Windows, macOS, Linux, ou le bac à sable Python d'une IA).
No install needed: any Python 3.9+ (Windows, macOS, Linux, or an AI's Python sandbox).

  python deckhtml.py compile brief.json -o presentation.html   # DeckSpec JSON -> HTML autonome
  python deckhtml.py check brief.json                          # erreurs avec chemins JSON
  python deckhtml.py components                                # catalogue des composants
  python deckhtml.py new -o brief.json                         # brief de départ valide

Généré par `python -m deckhtml build-skill` ; ne pas éditer.
"""
import atexit
import base64
import io
import shutil
import sys
import tempfile
import zipfile

_PAYLOAD = (
%(payload)s
)


def _main():
    tmp = tempfile.mkdtemp(prefix="deckhtml-")
    atexit.register(shutil.rmtree, tmp, True)
    zipfile.ZipFile(io.BytesIO(base64.b64decode("".join(_PAYLOAD)))).extractall(tmp)
    sys.path.insert(0, tmp)
    from deckhtml.cli import main
    return main()


if __name__ == "__main__":
    sys.exit(_main())
'''


def build_onefile(root: Path, out: Path) -> Path:
    """Pack the stdlib-only compiler into one runnable .py file (zip payload, base64)."""
    import base64
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted((root / "deckhtml").rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix in (".py", ".css", ".js", ".html"):
                info = zipfile.ZipInfo(f.relative_to(root).as_posix(), (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes(), compresslevel=9)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    lines = "\n".join(f'    "{b64[i:i + 96]}"' for i in range(0, len(b64), 96))
    out.write_text(ONEFILE_TEMPLATE % {"version": __version__, "payload": lines}, encoding="utf-8")
    return out


def build_studio(root: Path, out: Path, skill: str | None = None) -> Path:
    """Offline checker/repairer: wraps slides produced by any AI in the official runtime and runs the QA probe."""
    from .compiler import _letterbox, render_shell
    from .theme import build_theme
    js = lambda v: json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    shells = {lang: render_shell(lang, "%%DH_TITLE%%", "%%DH_STYLE%%", "%%DH_CSS%%", "%%DH_SLIDES%%") for lang in ("fr", "en")}
    t = build_theme({})
    probe = (root / "deckhtml" / "qa" / "geometry.js").read_text(encoding="utf-8")
    probe = re.sub(r"^/\*.*?\*/\s*", "", probe, flags=re.S)
    html = (root / "skill-src" / "studio.template.html").read_text(encoding="utf-8")
    from . import theme as th
    tjs = (root / "skill-src" / "studio.theme.js").read_text(encoding="utf-8")
    tjs = (tjs.replace("%%COLOR_NAMES%%", js(th.COLOR_NAMES)).replace("%%DEFAULT_PALETTES%%", js(th.DEFAULT_PALETTES))
              .replace("%%STYLES%%", js(th.STYLES)).replace("%%FONT_STACKS%%", js(th.FONT_STACKS)))
    html = html.replace("%%THEMEJS%%", tjs)
    tools = (root / "skill-src" / "studio.tools.js").read_text(encoding="utf-8")
    tools = tools.replace("%%PPTX%%", js(json.loads((root / "skill-src" / "pptx.parts.json").read_text(encoding="utf-8"))))
    html = html.replace("%%TOOLS%%", tools)
    html = (html.replace("%%SHELLS%%", js(shells)).replace("%%PROBE%%", js(probe.strip()))
                .replace("%%DEFAULT_THEME%%", js(t.css_vars() + _letterbox(t)))
                .replace("%%VERSION_JSON%%", js(__version__)).replace("%%VERSION%%", __version__)
                .replace("%%I18N%%", js(json.loads((root / "skill-src" / "studio.i18n.json").read_text(encoding="utf-8"))))
                .replace("%%SKILL%%", js(skill if skill is not None else render_skill(root)))
                .replace("%%COMPILER%%", js((root / "deckhtml.py").read_text(encoding="utf-8") if (root / "deckhtml.py").exists() else "")))
    out.write_text(html, encoding="utf-8")
    return out


def build(root: Path) -> int:
    skill = render_skill(root)
    (root / "schemas").mkdir(exist_ok=True)
    (root / "schemas" / "deck.schema.json").write_text(json.dumps(json_schema(), ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "SKILL.md").write_text(skill, encoding="utf-8")
    dst = root / "skill" / "deckhtml"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    (dst / "SKILL.md").write_text(skill, encoding="utf-8")
    shutil.copytree(root / "deckhtml", dst / "deckhtml", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(root / "schemas", dst / "schemas")
    (dst / "examples").mkdir()
    for f in sorted((root / "examples" / "specs").glob("*.json")):
        shutil.copy(f, dst / "examples" / f.name)
    (dst / "README.md").write_text(
        "# DeckHTML skill folder\n\nInstall this folder where your agent loads skills (e.g. `.claude/skills/deckhtml/`).\n"
        "`SKILL.md` is identical to the standalone file. From this folder:\n\n"
        "```\npython -m deckhtml compile brief.json -o presentation.html\npython -m deckhtml validate presentation.html --out qa   # optional, needs Playwright\n```\n",
        encoding="utf-8")
    comp = ["# DeckHTML — contrats des composants", "", "Généré par `python -m deckhtml build-skill` depuis le registre ; ne pas éditer.", "",
            "| Composant | Famille | P0 | Variantes | Données requises | Chiffré (source requise) |", "|---|---|---|---|---|---|"]
    for c in catalog():
        comp.append(f"| `{c['name']}` | {c['family']} | {'oui' if c['p0'] else ''} | {', '.join(c['variants'])} | "
                    f"{', '.join(REQUIRED.get(c['name'], [])) or '—'} | {'oui' if c['numeric'] else 'non'} |")
    comp += ["", "## Détails et exemples", ""]
    for c in catalog():
        comp += [f"### `{c['name']}` — {c['family']}", "", c["doc"], "", f"Limites : {c['limits'] or '—'}", "",
                 "```json", json.dumps(c["example"], ensure_ascii=False, indent=2), "```", ""]
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "COMPONENTS.md").write_text("\n".join(comp), encoding="utf-8")
    build_onefile(root, root / "deckhtml.py")
    build_studio(root, root / "deckhtml-studio.html", skill)
    shutil.copy(root / "deckhtml-studio.html", dst / "deckhtml-studio.html")
    shutil.copy(root / "deckhtml.py", dst / "deckhtml.py")
    size = len(skill.encode("utf-8"))
    print(f"OK SKILL.md ({size // 1024} KB) + skill/deckhtml/ + schemas/deck.schema.json")
    return 0
