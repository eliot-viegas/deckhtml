"""DeckSpec normalisation and validation with JSON paths.

The JSON Schema in ``schemas/deck.schema.json`` describes the structure for external tools;
this module enforces the same structure plus semantic rules a schema cannot express
(cardinalities, unresolved references, finite numbers, evidence status, density budgets,
hostile strings). Every problem is reported with a JSON path, slide id and suggestion.
"""
from __future__ import annotations

import copy
import re
from typing import Any

from .components import REGISTRY, resolve
from .components.fields import check_fields
from .util import Issue, looks_like_html, plain

SCHEMA_VERSION = "1.0"
LAYOUTS = {"cover", "closing", "section", "statement", "content", "references"}
DATA_STATUS = {"observed", "reported", "estimated", "forecast", "illustrative", "conceptual", "unknown"}
NEEDS_SOURCE = {"observed", "reported"}
CARD_STYLES = {"none", "card", "dark", "accent", "flat", "top", "ghost"}
SOURCE_KINDS = {"dataset", "report", "article", "book", "web", "file", "interview", "illustrative", "user", "law", "other"}
BLOCK_KEYS = {"component", "variant", "data", "title", "meta", "card", "weight", "id", "direction", "items", "weights"}
SLIDE_KEYS = {"id", "layout", "title", "notes", "section", "kicker", "subtitle", "lead", "tone", "variant", "sourceIds",
              "dataStatus", "columns", "rows", "arrange", "blocks", "visual", "authors", "authorsLabel", "footnote", "context",
              "meta", "cta", "glow", "titleSize", "number", "transition"}
TRANSITIONS = {"fade", "slide", "zoom", "rise", "none"}
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,40}$")


def _ratio(v: Any) -> list[float] | None:
    if isinstance(v, str) and re.fullmatch(r"\d+(\.\d+)?(/\d+(\.\d+)?)+", v):
        return [float(x) for x in v.split("/")]
    if isinstance(v, list) and v and all(isinstance(x, (int, float)) and x > 0 for x in v):
        return [float(x) for x in v]
    return None


def normalize_block(b: Any) -> Any:
    """Accept flat blocks ({component, labels, values}) or {component, data:{…}}; resolve aliases."""
    if not isinstance(b, dict):
        return b
    b = dict(b)
    comp = b.get("component")
    if comp == "group":
        b["items"] = [normalize_block(x) for x in b.get("items", [])]
        return b
    if isinstance(comp, str):
        b["component"] = resolve(comp)
        if comp in ("scorecard",) and not b.get("variant"):
            b["variant"] = "scorecard"
        if comp == "browser" and not b.get("variant"):
            b["variant"] = "browser"
        if comp == "process" and not b.get("variant"):
            b["variant"] = "process"
    if "data" not in b:
        b["data"] = {k: v for k, v in b.items() if k not in BLOCK_KEYS}
        for k in list(b):
            if k not in BLOCK_KEYS:
                b.pop(k)
    return b


def normalize(spec: dict) -> dict:
    """Return a normalised deep copy (aliases, legacy layouts from the V3 design proposal)."""
    s = copy.deepcopy(spec)
    for sl in s.get("slides", []) if isinstance(s.get("slides"), list) else []:
        if not isinstance(sl, dict):
            continue
        lay = sl.get("layout")
        # legacy / illustrative contract: {"layout":"chart-with-insight","visual":{…},"insight":{…}}
        if lay in ("chart-with-insight", "visual-insight", "evidence"):
            blocks = []
            if sl.get("visual"):
                blocks.append(sl.pop("visual"))
            if sl.get("insight"):
                ins = sl.pop("insight")
                item = {"label": ins.get("label"), "text": ins.get("description") or ins.get("text")}
                if isinstance(ins.get("value"), (int, float)):
                    item.update({k: ins[k] for k in ("value", "unit", "decimals", "prefix", "signed") if k in ins})
                elif ins.get("value") is not None:
                    item["display"] = str(ins["value"])
                blocks.append({"component": "insight", "card": "dark", "data": {"items": [{k: v for k, v in item.items() if v is not None}]}})
            sl["blocks"] = blocks + sl.get("blocks", [])
            sl.setdefault("columns", [3, 2])
            sl["layout"] = "content"
        elif lay in ("full", "split", "visual", "grid", "stack", "chart"):
            sl["layout"] = "content"
            if sl.get("visual"):
                sl.setdefault("blocks", []).insert(0, sl.pop("visual"))
        elif lay == "kpis":
            sl["layout"] = "content"
        elif lay in ("title", "hero"):
            sl["layout"] = "cover"
        elif lay in ("conclusion", "end", "questions", "qa"):
            sl["layout"] = "closing"
        elif lay is None:
            sl["layout"] = "content"
        if sl.get("visual") and sl.get("layout") in ("cover", "closing"):
            sl["visual"] = normalize_block(sl["visual"])
        sl["blocks"] = [normalize_block(b) for b in sl.get("blocks", [])] if isinstance(sl.get("blocks", []), list) else sl.get("blocks")
    return s


def _check_strings(obj: Any, path: str, issues: list, slide_id: str | None) -> None:
    """Reject anything that looks like HTML in any string of the spec (except sanitised SVG / data URIs)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("svg", "src"):
                continue
            _check_strings(v, f"{path}.{k}", issues, slide_id)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _check_strings(v, f"{path}[{i}]", issues, slide_id)
    elif isinstance(obj, str):
        if looks_like_html(obj):
            issues.append(Issue("error", "security", "HTML interdit dans les chaînes", path, slide_id,
                                "Texte brut uniquement ; **mot** pour l'accent ; écrire « a < b » avec espaces."))
        if "javascript:" in obj.lower():
            issues.append(Issue("error", "security", "URL javascript: interdite", path, slide_id))
    elif isinstance(obj, float):
        if obj != obj or obj in (float("inf"), float("-inf")):
            issues.append(Issue("error", "value", "Nombre non fini", path, slide_id))


def _walk_blocks(blocks: list, path: str):
    for i, b in enumerate(blocks):
        p = f"{path}[{i}]"
        yield b, p
        if isinstance(b, dict) and b.get("component") == "group":
            yield from _walk_blocks(b.get("items", []), f"{p}.items")


def validate(spec: Any) -> list[Issue]:
    """Validate a *normalised* spec. Returns issues (errors block compilation)."""
    iss: list[Issue] = []
    if not isinstance(spec, dict):
        return [Issue("error", "type", "Le DeckSpec doit être un objet JSON", "$")]
    if str(spec.get("schemaVersion", SCHEMA_VERSION)).split(".")[0] != SCHEMA_VERSION.split(".")[0]:
        iss.append(Issue("error", "version", f"schemaVersion {spec.get('schemaVersion')!r} non supportée (attendu {SCHEMA_VERSION})", "$.schemaVersion"))
    meta = spec.get("meta")
    if not isinstance(meta, dict):
        iss.append(Issue("error", "missing", "meta requis", "$.meta"))
        meta = {}
    if not meta.get("title"):
        iss.append(Issue("error", "missing", "meta.title requis", "$.meta.title"))
    lang = meta.get("language")
    if not isinstance(lang, str) or not re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", lang or ""):
        iss.append(Issue("error", "missing", "meta.language requis (ex. fr, en, fr-CA)", "$.meta.language"))
    _check_strings(meta, "$.meta", iss, None)
    theme = spec.get("theme", {})
    if theme and not isinstance(theme, dict):
        iss.append(Issue("error", "type", "theme doit être un objet", "$.theme"))
    elif theme:
        if theme.get("style") and theme["style"] not in ("consulting", "academic", "technical", "product", "finance", "editorial"):
            iss.append(Issue("error", "value", f"style inconnu {theme['style']!r}", "$.theme.style"))
        if theme.get("mode") and theme["mode"] not in ("light", "dark"):
            iss.append(Issue("error", "value", "mode : light ou dark", "$.theme.mode"))
    # sources
    src_ids = set()
    for i, s in enumerate(spec.get("sources", []) or []):
        p = f"$.sources[{i}]"
        if not isinstance(s, dict) or not s.get("id") or not s.get("label"):
            iss.append(Issue("error", "missing", "Source : id et label requis", p))
            continue
        if s["id"] in src_ids:
            iss.append(Issue("error", "duplicate", f"Source dupliquée {s['id']!r}", f"{p}.id"))
        src_ids.add(s["id"])
        if s.get("kind") and s["kind"] not in SOURCE_KINDS:
            iss.append(Issue("error", "value", f"kind de source inconnu {s['kind']!r}", f"{p}.kind"))
        url = s.get("url")
        if url and not re.match(r"^https?://", url):
            iss.append(Issue("error", "security", "URL de source : http(s) uniquement", f"{p}.url"))
        _check_strings({k: v for k, v in s.items() if k != "url"}, p, iss, None)
    slides = spec.get("slides")
    if not isinstance(slides, list) or not slides:
        iss.append(Issue("error", "missing", "slides : liste non vide requise", "$.slides"))
        return iss
    ids = set()
    for si, sl in enumerate(slides):
        p = f"$.slides[{si}]"
        if not isinstance(sl, dict):
            iss.append(Issue("error", "type", "Diapositive : objet attendu", p))
            continue
        sid = sl.get("id")
        if not isinstance(sid, str) or not ID_RE.match(sid):
            iss.append(Issue("error", "missing", "id requis (lettres, chiffres, - ou _ ; commence par une lettre)", f"{p}.id"))
            sid = f"s{si + 1}"
        elif sid in ids:
            iss.append(Issue("error", "duplicate", f"id de diapositive dupliqué {sid!r}", f"{p}.id", sid))
        ids.add(sid)
        lay = sl.get("layout")
        if lay not in LAYOUTS:
            iss.append(Issue("error", "value", f"layout inconnu {lay!r} (attendu : {', '.join(sorted(LAYOUTS))})", f"{p}.layout", sid))
        if lay != "references" and not sl.get("title"):
            iss.append(Issue("error", "missing", "title requis", f"{p}.title", sid))
        if not isinstance(sl.get("notes"), str) or not sl["notes"].strip():
            iss.append(Issue("error", "missing", "notes (texte oral) requis", f"{p}.notes", sid,
                             "Écrire ce que l'orateur dit, calculs et limites compris."))
        _check_strings({k: v for k, v in sl.items() if k not in ("blocks", "visual")}, p, iss, sid)
        for k in sl:
            if k not in SLIDE_KEYS:
                iss.append(Issue("warning", "field", f"Champ de diapositive inconnu « {k} » ignoré", f"{p}.{k}", sid,
                                 f"Champs reconnus : {', '.join(sorted(SLIDE_KEYS))}"))
        t = plain(sl.get("title", ""))
        if (lay == "content" and len(t) > 90) or (lay == "statement" and len(t) > 140):
            iss.append(Issue("warning", "density", f"Titre de {len(t)} caractères (> 90) : risque de 3 lignes", f"{p}.title", sid,
                             "Titre-message de 40–75 caractères."))
        tr = sl.get("transition")
        if tr is not None and tr not in TRANSITIONS:
            iss.append(Issue("error", "value", f"transition inconnue {tr!r} (attendu : {', '.join(sorted(TRANSITIONS))})", f"{p}.transition", sid))
        ds = sl.get("dataStatus")
        if ds is not None and ds not in DATA_STATUS:
            iss.append(Issue("error", "value", f"dataStatus inconnu {ds!r}", f"{p}.dataStatus", sid))
        refs = sl.get("sourceIds") or []
        for k, ref in enumerate(refs):
            if ref not in src_ids:
                iss.append(Issue("error", "reference", f"Source inconnue {ref!r}", f"{p}.sourceIds[{k}]", sid,
                                 "Déclarer la source dans $.sources ou retirer la référence."))
        if sl.get("tone") and sl["tone"] not in ("light", "dark", "accent"):
            iss.append(Issue("error", "value", "tone : light, dark ou accent", f"{p}.tone", sid))
        cols = sl.get("columns")
        if cols is not None and _ratio(cols) is None:
            iss.append(Issue("error", "value", "columns : liste de poids positifs ou \"60/40\"", f"{p}.columns", sid))
        blocks = sl.get("blocks", [])
        if not isinstance(blocks, list):
            iss.append(Issue("error", "type", "blocks doit être une liste", f"{p}.blocks", sid))
            continue
        if lay == "content" and not blocks:
            iss.append(Issue("error", "missing", "Une diapositive content a au moins un bloc", f"{p}.blocks", sid))
        all_blocks = list(_walk_blocks(blocks, f"{p}.blocks"))
        if sl.get("visual") is not None:
            all_blocks.append((sl["visual"], f"{p}.visual"))
        numeric = False
        quote = False
        for b, bp in all_blocks:
            if not isinstance(b, dict):
                iss.append(Issue("error", "type", "Bloc : objet attendu", bp, sid))
                continue
            comp = b.get("component")
            if b.get("card") and b["card"] not in CARD_STYLES:
                iss.append(Issue("error", "value", f"card inconnu {b['card']!r}", f"{bp}.card", sid))
            if comp == "group":
                if b.get("direction", "column") not in ("row", "column"):
                    iss.append(Issue("error", "value", "direction : row ou column", f"{bp}.direction", sid))
                if not b.get("items"):
                    iss.append(Issue("error", "missing", "group.items vide", f"{bp}.items", sid))
                continue
            if comp not in REGISTRY:
                iss.append(Issue("error", "value", f"Composant inconnu {comp!r}", f"{bp}.component", sid,
                                 "Voir `python -m deckhtml components`."))
                continue
            c = REGISTRY[comp]
            v = b.get("variant")
            if v and v not in c.spec.variants:
                iss.append(Issue("error", "value", f"Variante {v!r} inconnue pour {comp} ({', '.join(c.spec.variants)})", f"{bp}.variant", sid))
            data = b.get("data")
            if not isinstance(data, dict):
                iss.append(Issue("error", "type", "data doit être un objet", f"{bp}.data", sid))
                continue
            for sev, msg, fp in check_fields(comp, data, f"{bp}.data"):
                iss.append(Issue(sev, "field", msg, fp, sid))
            for x in c.check({**data, "_variant": v or c.spec.variants[0]}, f"{bp}.data"):
                x.slideId = sid
                iss.append(x)
            if comp not in ("svg", "image"):
                _check_strings(data, f"{bp}.data", iss, sid)
            if comp == "insight":  # a text-only insight carries no figure
                items = data.get("items") or [data]
                numeric = numeric or any(isinstance(i, dict) and isinstance(i.get("value"), (int, float)) for i in items)
            else:
                numeric = numeric or c.spec.numeric
            quote = quote or comp == "quote"
        if numeric:
            if ds in NEEDS_SOURCE and not refs:
                iss.append(Issue("error", "evidence", f"dataStatus={ds} sans sourceIds", f"{p}.sourceIds", sid,
                                 "Citer la source ou passer en estimated/illustrative/unknown."))
            elif not refs and ds not in ("illustrative", "estimated", "forecast", "unknown", "conceptual"):
                iss.append(Issue("error", "evidence", "Données chiffrées sans source ni statut d'incertitude", f"{p}.dataStatus", sid,
                                 "Ajouter sourceIds ou dataStatus (illustrative, estimated, forecast, unknown)."))
        if quote and not refs:
            iss.append(Issue("error", "evidence", "Citation sans source", f"{p}.sourceIds", sid, "Une citation doit être vérifiable."))
    # deck-level rhythm diagnostics
    content_layouts = [(sl.get("id"), tuple(b.get("component") for b in sl.get("blocks", []) if isinstance(b, dict)))
                       for sl in slides if isinstance(sl, dict) and sl.get("layout") == "content"]
    run = 1
    for (a, ca), (b, cb) in zip(content_layouts, content_layouts[1:]):
        run = run + 1 if ca == cb else 1
        if run >= 3:
            iss.append(Issue("warning", "rhythm", f"3 diapositives consécutives avec la même composition {list(cb)}", "$.slides", b,
                             "Varier la composition selon le type de preuve."))
    # non-contiguous repetition: the same composition on many slides reads as a template
    from collections import Counter
    freq = Counter(comps for _, comps in content_layouts if comps)
    n_content = len(content_layouts)
    for comps, k in freq.items():
        if n_content >= 5 and k >= 3 and k / n_content >= 0.4:
            iss.append(Issue("warning", "rhythm", f"Composition {list(comps)} sur {k} des {n_content} diapositives de contenu", "$.slides",
                             suggestion="Varier : bandeau KPI + cartes, graphique + carte sombre, statement, schéma pleine largeur, tableau…"))
    card_grids = sum(1 for _, comps in content_layouts if comps == ("cards",))
    if card_grids >= 3:
        iss.append(Issue("warning", "rhythm", f"{card_grids} slides en simple grille de cartes : design générique", "$.slides"))
    return iss


def load(spec: dict) -> tuple[dict, list[Issue]]:
    """Normalise then validate; returns (normalised spec, issues)."""
    if not isinstance(spec, dict):
        return spec, [Issue("error", "type", "Le DeckSpec doit être un objet JSON", "$")]
    n = normalize(spec)
    return n, validate(n)
