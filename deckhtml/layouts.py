"""Slide compositions. The engine owns the zones (chrome, title, body, footer); components only
receive bounded boxes. Body geometry is derived from the 1600×900 canvas and title length."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .components import REGISTRY, Ctx
from .components.base import text_w
from .util import Issue, esc, inline, merge_attrs, plain

W, H = 1600, 900
MARGIN_X = 80
BODY_W = W - 2 * MARGIN_X
BODY_BOTTOM = 80
GAP = 28
CARD_PAD_X, CARD_PAD_Y = 30, 28
FIT = {"insight", "points", "text", "quote", "cards", "recommendations", "kpis", "table"}
FIT_CARD = {"insight", "points", "text", "quote"}  # short text in a panel: panel = content height, top-aligned
DIAGRAMS = {"flow", "erd", "concept", "matrix2x2", "timeline", "gantt", "stepper", "crossval", "svg", "device"}
KIND_LABEL = {"fr": {"law": "Texte juridique", "dataset": "Données", "report": "Rapport", "article": "Article", "book": "Ouvrage",
                     "web": "Site web", "file": "Fichier", "interview": "Entretien", "illustrative": "Illustratif", "user": "Fourni", "other": "Autre"},
              "en": {"law": "Legal text", "dataset": "Dataset", "report": "Report", "article": "Article", "book": "Book",
                     "web": "Website", "file": "File", "interview": "Interview", "illustrative": "Illustrative", "user": "Provided", "other": "Other"}}

I18N = {
    "fr": {"source": "Source", "sources": "Sources", "page": "Diapositive",
           "status": {"estimated": "Estimation", "forecast": "Prévision", "illustrative": "Données illustratives",
                      "conceptual": "Schéma conceptuel", "unknown": "Source à confirmer"},
           "refs": "Références", "refs_title": "Sources et références"},
    "en": {"source": "Source", "sources": "Sources", "page": "Slide",
           "status": {"estimated": "Estimate", "forecast": "Forecast", "illustrative": "Illustrative data",
                      "conceptual": "Conceptual diagram", "unknown": "Source to be confirmed"},
           "refs": "References", "refs_title": "Sources and references"},
}


def tr(lang: str) -> dict:
    return I18N["fr" if lang.lower().startswith("fr") else "en"]


@dataclass
class DeckCtx:
    spec: dict
    theme: object
    lang: str
    sections: list[str]
    sources: dict
    issues: list[Issue]
    total: int


def _weights(v, n: int) -> list[float]:
    if isinstance(v, str) and "/" in v:
        w = [float(x) for x in v.split("/")]
    elif isinstance(v, list) and v:
        w = [float(x) for x in v]
    else:
        w = [1.0] * n
    if len(w) != n:
        w = (w + [1.0] * n)[:n]
    return w


def title_lines(title: str, size: float = 54, width: float = 1380) -> int:
    """Estimated title lines (only used to size component bounds; the layout itself flows)."""
    return max(1, math.ceil(text_w(title, size, True) * 0.86 / width))


# --------------------------------------------------------------------------- blocks
def render_block(b: dict, w: float, h: float, sid: str, idx: list, deck: DeckCtx, delay: int) -> str:
    """Render a block (component or nested group) inside a w×h box."""
    card = b.get("card", "none")
    if b.get("component") == "group":
        items = b.get("items", [])
        direction = b.get("direction", "column")
        ws = _weights(b.get("weights"), len(items))
        tot = sum(ws)
        inner = []
        for k, (it, wt) in enumerate(zip(items, ws)):
            if direction == "row":
                cw, chh = (w - GAP * (len(items) - 1)) * wt / tot, h
            else:
                cw, chh = w, (h - GAP * (len(items) - 1)) * wt / tot
            inner.append(render_block(it, cw, chh, sid, idx, deck, delay + 80 * k))
        tmpl = " ".join(f"minmax(0,{wt:g}fr)" for wt in ws)
        prop = "grid-template-columns" if direction == "row" else "grid-template-rows"
        return f'<div class="grp" style="display:grid;{prop}:{tmpl};gap:{GAP}px;min-height:0;min-width:0">{"".join(inner)}</div>'
    comp = REGISTRY[b["component"]]
    variant = b.get("variant") or comp.spec.variants[0]
    pad_x = CARD_PAD_X * 2 if card not in ("none", "ghost") else 0
    pad_y = CARD_PAD_Y * 2 if card not in ("none", "ghost") else 0
    head_h = 40 if b.get("title") else 0
    idx[0] += 1
    ctx = Ctx(slide_id=sid, w=max(120, w - pad_x), h=max(80, h - pad_y - head_h), variant=variant, theme=deck.theme,
              lang=deck.lang, delay=delay, block_index=idx[0])
    out = comp.render(b["data"], ctx)
    if out.metrics.get("roomy") is not None:
        idx.append(bool(out.metrics["roomy"]))
    for wi in out.warnings:
        wi.slideId = sid
        deck.issues.append(wi)
    cls = "blk"
    if (card in ("none", None, "ghost") and b["component"] in FIT) or b["component"] in FIT_CARD:
        cls += " fit"
    if card not in ("none", None):
        cls += " card" + ("" if card == "card" else f" {card}")
    head = ""
    if b.get("title"):
        meta = f'<span class="meta">{inline(b["meta"])}</span>' if b.get("meta") else ""
        head = f'<div class="blk-h"><h3>{inline(b["title"])}</h3>{meta}</div>'
    return (f'<div class="{cls}" data-component="{esc(b["component"])}" data-variant="{esc(variant)}">{head}'
            f'<div class="viz">{merge_attrs(out.markup)}</div></div>')


# --------------------------------------------------------------------------- chrome
def chrome(sl: dict, deck: DeckCtx) -> str:
    parts = ['<div class="s-bar" aria-hidden="true"></div>']
    opts = deck.spec.get("options", {}) or {}
    tracker = ""
    if deck.sections and opts.get("tracker", True) and len(deck.sections) > 1:
        cur = sl.get("section")
        lis = "".join(f'<li class="{"on" if s == cur else ""}">{esc(s)}</li>' for s in deck.sections)
        tracker = f'<ol class="tracker" aria-label="Sections">{lis}</ol>'
    ctxt = sl.get("context", deck.spec.get("meta", {}).get("context"))
    pill = f'<span class="ctx">{inline(ctxt)}</span>' if ctxt else ""
    if tracker or pill:
        parts.append(f'<header class="s-top">{tracker or "<span></span>"}{pill}</header>')
    return "".join(parts)


def footer(sl: dict, deck: DeckCtx, n: int) -> str:
    t = tr(deck.lang)
    refs = [deck.sources[r] for r in sl.get("sourceIds", []) if r in deck.sources]
    bits = []
    st = sl.get("dataStatus")
    comps = {b.get("component") for b in sl.get("blocks", []) if isinstance(b, dict)} | {(sl.get("visual") or {}).get("component")}
    if st == "conceptual" and not comps & DIAGRAMS:
        st = None  # a "conceptual diagram" badge on a text-only slide would be misleading
    if st in t["status"]:
        bits.append(f'<span class="status">{esc(t["status"][st])}</span>')
    if refs:
        lab = t["sources"] if len(refs) > 1 else t["source"]
        txt = " ; ".join(_source_short(s) for s in refs) if deck.lang.startswith("fr") else "; ".join(_source_short(s) for s in refs)
        bits.append(f'{esc(lab)}{" :" if deck.lang.startswith("fr") else ":"} {inline(txt)}')
    if sl.get("footnote"):
        bits.append(("· " if refs else "") + inline(sl["footnote"]))
    src = f'<span class="src">{" ".join(bits)}</span>' if bits else "<span></span>"
    return f'<footer class="s-foot">{src}<span class="pg" aria-label="{esc(t["page"])} {n}">{n:02d}</span></footer>'


def _source_short(s: dict) -> str:
    out = s["label"]
    if s.get("year"):
        out += f" ({s['year']})"
    return out


# --------------------------------------------------------------------------- layouts
def body_top(sl: dict) -> tuple[int, int]:
    y = 100
    if sl.get("kicker"):
        y += 33
    lines = title_lines(sl.get("title", ""))
    y += round(lines * 54 * 1.08)
    if sl.get("subtitle"):
        y += 14 + round(math.ceil(text_w(sl["subtitle"], 24) / 1100) * 24 * 1.35)
    return y + 38, lines


def layout_content(sl: dict, deck: DeckCtx, n: int) -> str:
    top, lines = body_top(sl)
    if lines > 2:
        deck.issues.append(Issue("warning", "density", f"Titre sur {lines} lignes estimées", "$.title", sl["id"],
                                 "Raccourcir le titre-message."))
    blocks = sl.get("blocks", [])
    direction = sl.get("arrange", "row")
    ws = _weights(sl.get("columns") if direction == "row" else sl.get("rows"), len(blocks))
    tot = sum(ws)
    bh = H - BODY_BOTTOM - top
    idx = [0]
    inner = []
    for k, (b, wt) in enumerate(zip(blocks, ws)):
        if direction == "row":
            w, h = (BODY_W - GAP * (len(blocks) - 1)) * wt / tot, bh
        else:
            w, h = BODY_W, (bh - GAP * (len(blocks) - 1)) * wt / tot
        inner.append(render_block(b, w, h, sl["id"], idx, deck, 120 + 140 * k))
    flags = idx[1:]
    textual = {"cards", "points", "text", "recommendations"}
    if blocks and flags and all(flags) and all(b.get("component") in textual for b in blocks):
        deck.issues.append(Issue("warning", "empty-space", "Contenu textuel court : la zone de contenu reste en partie vide",
                                 "$.blocks", sl["id"], "Ajouter un visuel de preuve, associer un bandeau KPI/schéma, "
                                 "ou passer en layout statement avec ces blocs."))
    tmpl = " ".join(f"minmax(0,{wt:g}fr)" for wt in ws)
    prop = "grid-template-columns" if direction == "row" else "grid-template-rows"
    kicker = f'<span class="kicker">{inline(sl["kicker"])}</span>' if sl.get("kicker") else ""
    sub = f'<p class="s-sub">{inline(sl["subtitle"])}</p>' if sl.get("subtitle") else ""
    head = f'<div class="s-head">{kicker}<h2 class="s-title m-rev" style="--d:0ms">{inline(sl["title"])}</h2>{sub}</div>'
    body = f'<div class="s-body" style="{prop}:{tmpl}">{"".join(inner)}</div>'
    return chrome(sl, deck) + f'<div class="s-main">{head}{body}</div>' + footer(sl, deck, n)


def _cover_size(title: str, col_w: float, sizes=(96, 88, 84, 76, 68, 60, 54), max_lines: int = 3) -> int:
    for s in sizes:
        if math.ceil(text_w(title, s, True) * 1.06 / col_w) <= max_lines:
            return s
    return sizes[-1]


def layout_cover(sl: dict, deck: DeckCtx, n: int, closing: bool = False) -> str:
    variant = sl.get("variant", "split")
    vis = sl.get("visual")
    if vis is None and sl.get("blocks"):
        vis = sl["blocks"][0]
    has_vis = vis is not None
    if not has_vis and variant == "split":
        variant = "editorial" if not closing else "center"
    novis = "" if has_vis else " novis"
    meta = deck.spec.get("meta", {})
    cols = sl.get("columns")
    ws = _weights(cols or [1.05, 0.95], 2)
    if variant == "split":
        text_w_px = (W - 160 - 64) * ws[0] / sum(ws)
        vis_w, vis_h = (W - 160 - 64) * ws[1] / sum(ws), 900 - 96 - 88
    elif variant == "hero":
        text_w_px, vis_w, vis_h = 1300, BODY_W, 300
    elif variant == "editorial":
        text_w_px, vis_w, vis_h = ((W - 160 - 64) * 1.35 / 2 if has_vis else 1250), (W - 160 - 64) * 0.65 / 2, 600
    else:
        text_w_px, vis_w, vis_h = 1200, 900, 300
    title = sl.get("title", "")
    sizes = (112, 104, 96, 88, 84, 76, 68, 60, 54) if not has_vis else (96, 88, 84, 76, 68, 60, 54)
    size = sl.get("titleSize") or _cover_size(title, text_w_px, sizes, max_lines=3 if variant != "hero" else 2)
    t = []
    if sl.get("kicker"):
        t.append(f'<span class="eyebrow m-rev" style="--d:0ms">{inline(sl["kicker"])}</span>')
    t.append(f'<h1 class="m-rev" style="--d:80ms">{inline(title)}</h1>')
    lead = sl.get("lead", sl.get("subtitle"))
    if lead:
        t.append(f'<p class="lead m-rev" style="--d:220ms">{inline(lead)}</p>')
    m = sl.get("meta") if "meta" in sl else (meta.get("subtitle") if not closing else None)
    if m:
        t.append(f'<p class="meta m-rev" style="--d:300ms">{inline(m)}</p>')
    authors = sl.get("authors", meta.get("authors") if not closing else sl.get("authors"))
    if authors:
        lab = sl.get("authorsLabel")
        lab_html = f'<span class="eyebrow">{inline(lab)}</span>' if lab else ""
        names = " · ".join(esc(plain(a)) for a in authors) if isinstance(authors, list) else inline(authors)
        t.append(f'<div class="who m-rev" style="--d:380ms">{lab_html}{names}</div>')
    if sl.get("cta"):
        t.append(f'<p class="lead m-rev" style="--d:420ms;color:var(--text);font-weight:650">{inline(sl["cta"])}</p>')
    vis_html = ""
    if has_vis:
        idx = [0]
        card = vis.get("card", "card")
        vb = dict(vis)
        vb["card"] = card
        inner = render_block(vb, vis_w, vis_h, sl["id"], idx, deck, 250)
        glow = '<div class="glow" aria-hidden="true"></div>' if sl.get("glow", True) else ""
        vis_html = f'<div class="cvis">{glow}{inner}</div>'
    style = f"--h1:{size}px"
    if variant == "split":
        style += f";--cols:{ws[0]:g}fr {ws[1]:g}fr"
    cover = f'<div class="cover {variant}{novis}" style="{style}"><div class="ctext">{"".join(t)}</div>{vis_html}</div>'
    return '<div class="s-bar" aria-hidden="true"></div>' + cover + footer(sl, deck, n)


def layout_section(sl: dict, deck: DeckCtx, n: int) -> str:
    num = sl.get("number")
    if num is None:
        sec = sl.get("section")
        num = (deck.sections.index(sec) + 1) if sec in deck.sections else ""
    sub = f'<p class="m-rev" style="--d:200ms">{inline(sl["subtitle"])}</p>' if sl.get("subtitle") else ""
    return (chrome(sl, deck) + f'<div class="section-div"><div class="n m-pop" style="--d:0ms">{esc(f"{num:02d}" if isinstance(num, int) else num)}</div>'
            f'<div><h1 class="m-rev" style="--d:100ms">{inline(sl["title"])}</h1>{sub}</div></div>' + footer(sl, deck, n))


def layout_statement(sl: dict, deck: DeckCtx, n: int) -> str:
    """Typographic claim; optional blocks fill the remaining height underneath."""
    sub = f'<p class="sup m-rev" style="--d:250ms">{inline(sl["subtitle"])}</p>' if sl.get("subtitle") else ""
    kicker = f'<span class="kicker m-rev" style="--d:0ms">{inline(sl["kicker"])}</span>' if sl.get("kicker") else ""
    top = 120
    claim = f'<div class="statement">{kicker}<p class="big m-rev" style="--d:80ms">{inline(sl["title"])}</p>{sub}</div>'
    if not sl.get("blocks"):
        body = f'<div class="s-main" style="top:{top}px"><div class="s-body" style="align-content:center;grid-template-columns:1fr">{claim}</div></div>'
        return chrome(sl, deck) + body + footer(sl, deck, n)
    bs = sl["blocks"]
    ws = _weights(sl.get("columns"), len(bs))
    tot = sum(ws)
    claim_h = math.ceil(text_w(sl["title"], 56, True) * 0.86 / 1240) * 56 * 1.1 + (33 if sl.get("kicker") else 0) + \
        (30 + math.ceil(text_w(sl.get("subtitle", ""), 24) / 980) * 35 if sl.get("subtitle") else 0)
    hh = max(200, 900 - top - 80 - claim_h - 40)
    idx = [0]
    inner = [render_block(b, (BODY_W - GAP * (len(bs) - 1)) * wt / tot, hh, sl["id"], idx, deck, 450 + 120 * k)
             for k, (b, wt) in enumerate(zip(bs, ws))]
    tmpl = " ".join(f"minmax(0,{wt:g}fr)" for wt in ws)
    blocks = f'<div style="display:grid;grid-template-columns:{tmpl};gap:{GAP}px;min-height:0;align-items:end">{"".join(inner)}</div>'
    claim_top = claim.replace('class="statement"', 'class="statement" style="align-content:start"')
    body = (f'<div class="s-main" style="top:{top}px"><div class="s-body" style="grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr);gap:40px">'
            f'{claim_top}{blocks}</div></div>')
    return chrome(sl, deck) + body + footer(sl, deck, n)


def layout_references(sl: dict, deck: DeckCtx, n: int) -> str:
    t = tr(deck.lang)
    sl = dict(sl)
    sl.setdefault("title", t["refs_title"])
    items = []
    for i, s in enumerate(deck.spec.get("sources", [])):
        bits = [inline(s["label"])]
        for k in ("publisher", "year", "page"):
            if s.get(k):
                bits.append(esc(str(s[k])))
        if s.get("url"):
            bits.append(f'<span>{esc(s["url"])}</span>')
        kl = KIND_LABEL["fr" if deck.lang.startswith("fr") else "en"]
        kind = f' <span class="k">· {esc(kl.get(s.get("kind", ""), ""))}</span>' if s.get("kind") else ""
        items.append(f'<li class="m-rev" style="--d:{min(900, 60 * i)}ms;break-inside:avoid;margin-bottom:18px">'
                     f'<b class="num">[{i + 1}]</b><div>{" · ".join(bits)}{kind}</div></li>')
    top, _ = body_top(sl)
    head = f'<div class="s-head"><h2 class="s-title">{inline(sl["title"])}</h2></div>'
    body = f'<div class="s-body" style="align-content:start"><ol class="refs" style="display:block;max-width:1300px">{"".join(items)}</ol></div>'
    return chrome(sl, deck) + f'<div class="s-main">{head}{body}</div>' + footer(sl, deck, n)


def render_slide(sl: dict, deck: DeckCtx, n: int) -> str:
    lay = sl.get("layout", "content")
    if lay == "cover":
        inner = layout_cover(sl, deck, n)
    elif lay == "closing":
        inner = layout_cover(sl, deck, n, closing=True)
    elif lay == "section":
        inner = layout_section(sl, deck, n)
    elif lay == "statement":
        inner = layout_statement(sl, deck, n)
    elif lay == "references":
        inner = layout_references(sl, deck, n)
    else:
        inner = layout_content(sl, deck, n)
    tone = sl.get("tone", "light")
    cls = "slide" + (f" tone-{tone}" if tone in ("dark", "accent") else "") + f" l-{lay}"
    label = plain(sl.get("title") or tr(deck.lang)["refs_title"])
    section = f' data-section="{esc(sl["section"])}"' if sl.get("section") else ""
    if sl.get("transition"):
        section += f' data-transition="{esc(sl["transition"])}"'
    notes = esc(sl.get("notes", "")).replace("\n", "&#10;")
    return (f'<section class="{cls}" id="{esc(sl["id"])}" aria-label="{esc(label)}" data-layout="{lay}"{section}>'
            f'{inner}<aside class="speaker-notes">{notes}</aside></section>')
