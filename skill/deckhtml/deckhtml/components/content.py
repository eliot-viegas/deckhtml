"""Editorial and evidence components: KPI strip, insight, cards, points, text, quote, analytical
table, recommendations, device mockups, images and sanitised custom SVG."""
from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET

from ..util import Issue, Rendered, esc, fmt_number, inline, plain, r
from .base import (REGISTRY, Ctx, Spec, big_value, check_numbers, check_text, component, finite, motion, need,
                   stagger, text_w, vfmt)

def _est_h(items: list, w: float, title_px: float, body_px: float, keys=("title", "text")) -> float:
    """Rough height (px) of a list of title+text items rendered in a column of width w."""
    tot = 0.0
    for it in items:
        t = it.get(keys[0]) or ""
        b = it.get(keys[1]) or ""
        tot += max(1, -(-text_w(t, title_px, True) // max(w, 1))) * title_px * 1.25
        tot += (-(-text_w(b, body_px) // max(w, 1))) * body_px * 1.45 + 44
    return tot


def roomy(ctx: "Ctx", est: float) -> bool:
    """True when the content would fill less than ~55 % of its box: use the larger type scale."""
    return est < ctx.h * 0.55


KIND_TAG = {"target": ("Objectif", "Target"), "forecast": ("Prévision", "Forecast"), "estimate": ("Estimation", "Estimate"),
            "illustrative": ("Illustratif", "Illustrative"), "budget": ("Budget", "Budget")}


# =========================================================================== KPI strip
@component(Spec(
    name="kpis", family="KPI strip", p0=True, numeric=True, variants=["strip", "dominant", "compact"],
    doc="2–4 mesures alignées sur une ligne de base commune. `kind` distingue réalisé, objectif, prévision, "
        "estimation (étiquette visible). Les compteurs finissent exactement sur la valeur formatée.",
    limits={"items": 4},
    example={"items": [{"value": 26.5, "decimals": 1, "unit": "%", "label": "taux de départ mensuel", "tone": "accent"},
                       {"value": 4000, "label": "membres, 13 attributs chacun"},
                       {"value": 10, "unit": "M€", "label": "objectif annuel", "kind": "target"}]}))
def kpis(data: dict, ctx: Ctx) -> Rendered:
    items = data["items"]
    n = len(items)
    variant = ctx.variant if ctx.variant in ("strip", "dominant", "compact") else "strip"
    base = 72 if variant == "compact" else 96
    col_w = ctx.w / n if variant != "dominant" else ctx.w / (n + 0.6)
    # fit the longest value into its column (never below 56px)
    longest = 0.0
    for it in items:
        s = vfmt(it["value"], ctx, int(it.get("decimals", 0)), it.get("unit", ""), it.get("prefix", ""), bool(it.get("signed"))) if finite(it.get("value")) else plain(it.get("display", ""))
        longest = max(longest, text_w(s, 1, True) * 1.08)
    kv = int(max(56, min(base, (col_w - 64) / max(longest, 0.1))))
    cells = []
    any_tag = any(it.get("kind") in KIND_TAG for it in items)
    for i, it in enumerate(items):
        d = stagger(i, n, ctx.delay + 100, 450)
        tone = {"accent": " acc", "positive": " pos", "negative": " neg"}.get(it.get("tone", ""), "")
        tag = ""
        if it.get("kind") in KIND_TAG:
            tag = f'<span class="tag">{esc(KIND_TAG[it["kind"]][0 if ctx.fr else 1])}</span>'
        elif any_tag:
            tag = '<span class="tag ghost" aria-hidden="true">·</span>'  # keeps value baselines aligned
        period = f' <span class="tab" style="white-space:nowrap">· {inline(it["period"])}</span>' if it.get("period") else ""
        extra = f'<div class="l" style="font-size:17px">{inline(it["text"])}</div>' if it.get("text") else ""
        cells.append(f'<div class="kpi" {motion("m-rev", d)}>{tag}<div class="v{tone}">{big_value(it, ctx, d + 100)}</div>'
                     f'<div class="l">{inline(it.get("label", ""))}{period}</div>{extra}</div>')
    cls = "kpis" + (" dominant" if variant == "dominant" else "") + (" compact" if variant == "compact" else "")
    border = "" if data.get("rule", True) else ";border-top:0"
    return Rendered(f'<div class="{cls}" style="--n:{n};--kv:{kv}px{border}">{"".join(cells)}</div>', [], {"fontSize": kv})


def _check_kpis(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "items", path, list, iss)
    if iss:
        return iss
    for i, it in enumerate(data["items"]):
        p = f"{path}.items[{i}]"
        if not finite(it.get("value")) and not it.get("display"):
            iss.append(Issue("error", "value", "value numérique finie (ou display textuel) requis", f"{p}.value"))
        check_text(it.get("label"), f"{p}.label", iss, 70, required=True)
        if it.get("kind") and it["kind"] not in ("actual", *KIND_TAG):
            iss.append(Issue("error", "value", f"kind inconnu {it['kind']!r}", f"{p}.kind"))
        dec = it.get("decimals", 0)
        if not isinstance(dec, int) or not 0 <= dec <= 4:
            iss.append(Issue("error", "value", "decimals entier 0–4", f"{p}.decimals"))
    if not 1 <= len(data["items"]) <= 4:
        iss.append(Issue("error", "density", "1 à 4 indicateurs par bandeau", f"{path}.items"))
    return iss


REGISTRY["kpis"].check = _check_kpis


# =========================================================================== insight
@component(Spec(
    name="insight", family="Preuve + insight / barres", numeric=True, variants=["stack"],
    doc="Grand chiffre + interprétation (souvent dans une carte sombre à côté d'une preuve). Plusieurs items séparés par un filet.",
    example={"items": [{"value": -30, "unit": "%", "label": "temps de préparation", "text": "Écart relatif simulé : (42 − 60) / 60"}]}))
def insight(data: dict, ctx: Ctx) -> Rendered:
    items = data.get("items") or [data]
    parts = []
    big = 120 if len(items) == 1 else 84
    for i, it in enumerate(items):
        d = ctx.delay + 200 + i * 250
        if i:
            parts.append("<hr>")
        val = big_value(it, ctx, d) if (finite(it.get("value")) or it.get("display")) else ""
        longest = text_w(vfmt(it["value"], ctx, int(it.get("decimals", 0)), it.get("unit", ""), it.get("prefix", ""), bool(it.get("signed"))) if finite(it.get("value")) else plain(it.get("display", "")), 1, True) * 1.08
        iv = int(max(52, min(big, (ctx.w - 10) / max(longest, .1))))
        # leave room for label and text lines inside the box height
        lines_h = 0.0
        if it.get("label"):
            lines_h += 14 + 24 * 1.3 * max(1, -(-text_w(it["label"], 24, True) // ctx.w))
        if it.get("text"):
            lines_h += 8 + 19 * 1.45 * max(1, -(-text_w(it["text"], 19) // ctx.w))
        avail = ctx.h / len(items) - lines_h - (21 if i else 0)
        iv = int(max(44, min(iv, avail / 0.95)))
        tone = {"positive": "var(--positiveText)", "negative": "var(--negativeText)", "text": "var(--text)"}.get(it.get("tone", ""), "")
        style = f"--iv:{iv}px" + (f";color:{tone}" if tone else "")
        parts.append(f'<div {motion("m-rev", d)}>' + (f'<div class="v" style="{style}">{val}</div>' if val else "")
                     + (f'<div class="l" style="margin-top:14px">{inline(it["label"])}</div>' if it.get("label") else "")
                     + (f'<div class="t" style="margin-top:8px">{inline(it["text"])}</div>' if it.get("text") else "") + "</div>")
    return Rendered(f'<div class="insight">{"".join(parts)}</div>', [], {})


def _check_insight(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    items = data.get("items") or [data]
    for i, it in enumerate(items):
        p = f"{path}.items[{i}]" if data.get("items") else path
        if "value" in it and not finite(it["value"]):
            iss.append(Issue("error", "value", "value doit être un nombre fini", f"{p}.value"))
        if "value" not in it and not it.get("display") and not it.get("text") and not it.get("label"):
            iss.append(Issue("error", "missing", "value, display, text ou label requis", p))
        check_text(it.get("display"), f"{p}.display", iss, 14)
        check_text(it.get("label"), f"{p}.label", iss, 80)
        check_text(it.get("text"), f"{p}.text", iss, 180)
    return iss


REGISTRY["insight"].check = _check_insight


# =========================================================================== cards
@component(Spec(
    name="cards", family="Cartes de synthèse", variants=["top", "plain", "flat", "dark-last", "dark-first"],
    doc="Groupes réels d'information (question/méthode/valeur, groupes de variables, options). Pas une grille par défaut : "
        "à utiliser quand le contenu est réellement parallèle. Liste, compteur et pied (KPI) facultatifs.",
    limits={"items": 4, "text": 160, "list": 7},
    example={"items": [{"eyebrow": "La question", "title": "Qui partira le mois prochain ?", "text": "Cibler les relances."},
                       {"eyebrow": "La méthode", "title": "Classification supervisée", "text": "Résultat connu pour 4 000 membres."}]}))
def cards(data: dict, ctx: Ctx) -> Rendered:
    items = data["items"]
    n = len(items)
    v = ctx.variant
    out = []
    for i, it in enumerate(items):
        d = stagger(i, n, ctx.delay + 100, 500)
        cls = "card"
        if v == "top":
            cls += " top"
        elif v == "flat":
            cls += " flat"
        elif v == "plain":
            cls += " plainish"
        if (v == "dark-last" and i == n - 1) or (v == "dark-first" and i == 0) or it.get("tone") == "dark":
            cls += " dark"
        if it.get("tone") == "accent":
            cls += " accent"
        parts = []
        if it.get("eyebrow"):
            parts.append(f'<span class="eyebrow">{inline(it["eyebrow"])}</span>')
        if it.get("number"):
            parts.append(f'<span class="num-big">{inline(it["number"])}</span>')
        if it.get("title"):
            cnt = f'<span class="cnt">{inline(it["count"])}</span>' if it.get("count") else ""
            parts.append(f'<h3>{cnt}{inline(it["title"])}</h3>')
        if finite(it.get("value")):
            parts.append(f'<div class="insight" style="height:auto"><div class="v" style="--iv:76px">{big_value(it, ctx, d + 150)}</div></div>')
        if it.get("text"):
            parts.append(f'<p>{inline(it["text"])}</p>')
        if it.get("sections"):
            for s in it["sections"]:
                parts.append(f'<span class="lab">{inline(s.get("label", ""))}</span><p style="color:var(--text)">{inline(s.get("text", ""))}</p>')
        if it.get("list"):
            parts.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in it["list"]) + "</ul>")
        if it.get("footer"):
            f = it["footer"]
            parts.append(f'<div class="foot"><span class="lab" style="margin:0">{inline(f.get("label", ""))}</span><span>{inline(f.get("text", ""))}</span></div>')
        out.append(f'<article class="{cls}" {motion("m-rev", d)}>{"".join(parts)}</article>')
    cols = data.get("columns") or n
    col_w = ctx.w / cols - 60
    est = max(_est_h([{"title": it.get("title"), "text": " ".join([it.get("text") or ""] + list(it.get("list") or []))}], col_w, 25, 19)
              + (60 if it.get("footer") else 0) + (30 if it.get("eyebrow") else 0) for it in items) * -(-n // cols)
    big = roomy(ctx, est)
    return Rendered(f'<div class="cards{" roomy" if big else ""}" style="--n:{cols}">{"".join(out)}</div>', [], {"roomy": big})


def _check_cards(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "items", path, list, iss)
    if iss:
        return iss
    for i, it in enumerate(data["items"]):
        p = f"{path}.items[{i}]"
        if not (it.get("title") or it.get("text") or it.get("list")):
            iss.append(Issue("error", "missing", "Carte vide", p))
        check_text(it.get("title"), f"{p}.title", iss, 60)
        check_text(it.get("text"), f"{p}.text", iss, 170)
        check_text(it.get("eyebrow"), f"{p}.eyebrow", iss, 30)
        for j, x in enumerate(it.get("list") or []):
            check_text(x, f"{p}.list[{j}]", iss, 60)
        if len(it.get("list") or []) > 8:
            iss.append(Issue("error", "density", "Plus de 8 lignes dans une carte", f"{p}.list"))
    if len(data["items"]) > 5:
        iss.append(Issue("error", "density", "Plus de 5 cartes : scinder", f"{path}.items"))
    return iss


REGISTRY["cards"].check = _check_cards


# =========================================================================== points
@component(Spec(
    name="points", family="Argumentation", variants=["list", "dense"],
    doc="Liste éditoriale numérotée (01, 02…) avec titre fort et explication ; alternative sobre aux cartes.",
    limits={"items": 5},
    example={"items": [{"title": "Plus efficace là où ça compte", "text": "+3,2 points de rappel"}, {"title": "Explicable", "text": "Coefficients standardisés"}]}))
def points(data: dict, ctx: Ctx) -> Rendered:
    items = data["items"]
    start = int(data.get("start", 1))
    numbered = data.get("numbered", True)
    lis = []
    for i, it in enumerate(items):
        d = stagger(i, len(items), ctx.delay + 120, 500)
        num = f'<span class="n">{start + i:02d}</span>' if numbered else '<span class="n">—</span>'
        body = f'<h3>{inline(it.get("title", ""))}</h3>' + (f'<p>{inline(it["text"])}</p>' if it.get("text") else "")
        lis.append(f'<li {motion("m-rev", d)}>{num}{body}</li>')
    dense = ctx.variant == "dense" or len(items) > 4
    big = not dense and roomy(ctx, _est_h(items, ctx.w - 100, 26, 20))
    cls = "points" + (" dense" if dense else "") + (" roomy" if big else "")
    return Rendered(f'<ol class="{cls}">{"".join(lis)}</ol>', [], {"roomy": big})


def _check_points(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "items", path, list, iss)
    if iss:
        return iss
    for i, it in enumerate(data["items"]):
        check_text(it.get("title"), f"{path}.items[{i}].title", iss, 70, required=True)
        check_text(it.get("text"), f"{path}.items[{i}].text", iss, 150)
    if len(data["items"]) > 6:
        iss.append(Issue("error", "density", "Plus de 6 points", f"{path}.items"))
    return iss


REGISTRY["points"].check = _check_points


# =========================================================================== text
@component(Spec(
    name="text", family="Texte", variants=["paragraphs", "bullets"],
    doc="Paragraphe court ou puces. À réserver aux synthèses : une slide analytique doit montrer une preuve visuelle.",
    limits={"chars": 420},
    example={"bullets": ["Premier point", "Second point"]}))
def text_block(data: dict, ctx: Ctx) -> Rendered:
    parts = []
    k = 0
    if data.get("lead"):
        parts.append(f'<p {motion("m-rev", ctx.delay)} style="font-size:30px;font-weight:650;line-height:1.3">{inline(data["lead"])}</p>')
    for p in data.get("paragraphs") or []:
        k += 1
        parts.append(f'<p {motion("m-rev", ctx.delay + 100 * k)}>{inline(p)}</p>')
    if data.get("bullets"):
        parts.append("<ul>" + "".join(f'<li {motion("m-rev", ctx.delay + 120 + 90 * i)}>{inline(b)}</li>' for i, b in enumerate(data["bullets"])) + "</ul>")
    return Rendered(f'<div class="text">{"".join(parts)}</div>', [], {})


def _check_text_block(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    total = 0
    for k in ("paragraphs", "bullets"):
        for i, s in enumerate(data.get(k) or []):
            check_text(s, f"{path}.{k}[{i}]", iss, 220)
            total += len(plain(s)) if isinstance(s, str) else 0
    check_text(data.get("lead"), f"{path}.lead", iss, 140)
    if not (data.get("paragraphs") or data.get("bullets") or data.get("lead")):
        iss.append(Issue("error", "missing", "paragraphs, bullets ou lead requis", path))
    if total > 520:
        iss.append(Issue("error", "density", f"{total} caractères de texte : pavé illisible", path,
                         suggestion="Déplacer le détail dans les notes, garder 3 idées."))
    if len(data.get("bullets") or []) > 6:
        iss.append(Issue("error", "density", "Plus de 6 puces", f"{path}.bullets"))
    return iss


REGISTRY["text"].check = _check_text_block


# =========================================================================== quote
@component(Spec(
    name="quote", family="Citation vérifiée", variants=["large"],
    doc="Citation exacte avec auteur ; la slide doit référencer une source (sourceIds). Jamais de citation inventée.",
    example={"text": "Le texte exact de la citation.", "author": "Nom de l'auteur", "role": "Fonction, année"}))
def quote(data: dict, ctx: Ctx) -> Rendered:
    role = f', {inline(data["role"])}' if data.get("role") else ""
    return Rendered(f'<figure class="quote"><blockquote {motion("m-rev", ctx.delay)}>{inline(data["text"])}</blockquote>'
                    f'<cite {motion("m-fade", ctx.delay + 400)}><b>{inline(data["author"])}</b>{role}</cite></figure>', [], {})


def _check_quote(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    check_text(data.get("text"), f"{path}.text", iss, 260, required=True)
    check_text(data.get("author"), f"{path}.author", iss, 80, required=True)
    return iss


REGISTRY["quote"].check = _check_quote


# =========================================================================== table
def _cell(v, col: dict, ctx: Ctx) -> tuple[str, str]:
    cls = []
    style = col.get("style", "")
    if style in ("strong", "muted", "mono"):
        cls.append(style)
    if col.get("align") == "right" or style in ("num", "delta") or (finite(v) and col.get("align") != "left"):
        cls.append("r")
    if col.get("align") == "center":
        cls.append("c")
    if finite(v):
        s = vfmt(v, ctx, int(col.get("decimals", 0)), col.get("unit", ""), signed=style == "delta")
        if style == "delta":
            return " ".join(cls), f'<span class="{"delta-pos" if v > 0 else "delta-neg" if v < 0 else ""}">{esc(s)}</span>'
        return " ".join(cls), esc(s)
    return " ".join(cls), inline(v if v is not None else "—")


@component(Spec(
    name="table", family="Tableau analytique", p0=True, variants=["comparative", "compact"],
    doc="Tableau à en-tête contrasté, colonnes typées (num, delta, strong, muted, mono), unités par colonne, "
        "lignes mises en avant/total, numérotation en pastilles. Au-delà de la limite : scinder avec `continued`.",
    limits={"rows": 8, "columns": 6},
    example={"columns": [{"label": "Étape"}, {"label": "Données collectées"}, {"label": "Usage", "style": "muted"}],
             "rows": [["Connexion", "Identifiant, horodatage", "Authentifier"], ["Paiement", "Montant, moyen", "Encaisser"]],
             "numbered": True}))
def table(data: dict, ctx: Ctx) -> Rendered:
    cols = data["columns"]
    rows = data["rows"]
    def th(c: dict) -> str:
        cls = "r" if c.get("align") == "right" or c.get("style") in ("num", "delta") else ""
        unit = (f' <span style="text-transform:none;letter-spacing:0;opacity:.8">({esc(c["unit"])})</span>'
                if c.get("unit") and c.get("unitInHeader") else "")
        return f'<th class="{cls}">{inline(c["label"])}{unit}</th>'
    head = "".join(th(c) for c in cols)
    body = []
    start = int(data.get("start", 1))
    for i, row in enumerate(rows):
        cells = row["cells"] if isinstance(row, dict) else row
        trc = []
        if isinstance(row, dict) and row.get("highlight"):
            trc.append("hi")
        if isinstance(row, dict) and row.get("total"):
            trc.append("total")
        tds = []
        for j, (v, c) in enumerate(zip(cells, cols)):
            cls, html = _cell(v, c, ctx)
            if j == 0 and data.get("numbered"):
                html = f'<span class="badge">{start + i}</span>{html}'
                cls = (cls + " strong").strip()
            tds.append(f'<td class="{cls}">{html}</td>')
        body.append(f'<tr class="{" ".join(trc)}">{"".join(tds)}</tr>')
    variant = "compact" if ctx.variant == "compact" or len(rows) > 6 else ("roomy" if len(rows) <= 5 else "")
    cont = ""
    if data.get("continued"):
        cont = f'<p class="caption tbl-note">{esc(ctx.t("Suite du tableau précédent (en-têtes répétés).", "Continued from previous table (headers repeated)."))}</p>'
    note = f'<p class="caption tbl-note">{inline(data["note"])}</p>' if data.get("note") else ""
    html = (f'<div class="tbl-wrap m-rev" style="--d:{ctx.delay}ms"><table class="tbl {variant}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>{note}{cont}')
    return Rendered(html, [], {"rows": len(rows)})


def _check_table(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "columns", path, list, iss)
    need(data, "rows", path, list, iss)
    if iss:
        return iss
    nc = len(data["columns"])
    for j, c in enumerate(data["columns"]):
        check_text(c.get("label"), f"{path}.columns[{j}].label", iss, 32, required=True)
    for i, row in enumerate(data["rows"]):
        cells = row.get("cells") if isinstance(row, dict) else row
        p = f"{path}.rows[{i}]"
        if not isinstance(cells, list):
            iss.append(Issue("error", "type", "Ligne : liste de cellules attendue", p))
            continue
        if len(cells) != nc:
            iss.append(Issue("error", "cardinality", f"{len(cells)} cellules pour {nc} colonnes", p))
        for j, v in enumerate(cells):
            if v is not None and not isinstance(v, (str, int, float)) or isinstance(v, bool):
                iss.append(Issue("error", "type", "Cellule : texte, nombre ou null attendu", f"{p}[{j}]"))
            elif isinstance(v, float) and not finite(v):
                iss.append(Issue("error", "value", "Nombre non fini", f"{p}[{j}]"))
            elif isinstance(v, str):
                check_text(v, f"{p}[{j}]", iss, 90)
    if len(data["rows"]) > 9:
        iss.append(Issue("error", "density", f"{len(data['rows'])} lignes : scinder le tableau", f"{path}.rows",
                         suggestion="Deux slides, la seconde avec \"continued\": true et les mêmes colonnes."))
    if nc > 6:
        iss.append(Issue("error", "density", f"{nc} colonnes : trop pour une projection", f"{path}.columns"))
    return iss


REGISTRY["table"].check = _check_table


# =========================================================================== recommendations
@component(Spec(
    name="recommendations", family="Recommandations", p0=True, variants=["cards", "list", "roadmap"],
    doc="Actions avec justification, priorité, indicateur de suivi, responsable/échéance si connus. "
        "Aucun impact chiffré inventé : `impact` est un texte qualitatif sauf donnée sourcée.",
    limits={"items": 4},
    example={"items": [{"action": "Alerte précoce", "why": "Les visites chutent avant le départ", "metric": "Départs parmi les membres signalés", "owner": "CRM", "timing": "T1"},
                       {"action": "Réussir les 90 premiers jours", "why": "Le 1er mois concentre les départs", "metric": "Départs à 1 mois"}]}))
def recommendations(data: dict, ctx: Ctx) -> Rendered:
    items = data["items"]
    n = len(items)
    v = ctx.variant
    lab_why = ctx.t("Pourquoi", "Why")
    lab_kpi = ctx.t("Indicateur", "KPI")
    if v == "list":
        lis = []
        for i, it in enumerate(items):
            d = stagger(i, n, ctx.delay + 100, 500)
            meta = " · ".join(x for x in [it.get("owner"), it.get("timing"), it.get("priority")] if x)
            lis.append(f'<li {motion("m-rev", d)}><span class="n">{i + 1:02d}</span><h3>{inline(it["action"])}</h3>'
                       f'<p>{inline(it.get("why", ""))}' + (f' <b style="color:var(--text)">· {esc(lab_kpi)} : {inline(it["metric"])}</b>' if it.get("metric") else "")
                       + (f'<br><span style="font-size:17px">{inline(meta)}</span>' if meta else "") + "</p></li>")
        return Rendered(f'<ol class="points{" dense" if n > 3 else ""}">{"".join(lis)}</ol>', [], {})
    if v == "roadmap":
        cols = []
        for i, it in enumerate(items):
            d = stagger(i, n, ctx.delay + 150, 700)
            cols.append(f'<article {motion("m-rev", d)} style="position:relative;padding-top:46px">'
                        f'<span style="position:absolute;top:0;left:0;width:26px;height:26px;border-radius:50%;background:{"var(--accent)" if i == 0 else "var(--surface)"};border:3px solid var(--accent)"></span>'
                        f'<span class="eyebrow">{inline(it.get("timing") or ctx.t(f"Étape {i + 1}", f"Step {i + 1}"))}</span>'
                        f'<h3 style="font-size:26px;margin:10px 0 8px;line-height:1.2">{inline(it["action"])}</h3>'
                        f'<p style="font-size:19px;color:var(--muted);line-height:1.45">{inline(it.get("why", ""))}</p>'
                        + (f'<p style="font-size:17px;margin-top:12px"><b>{esc(lab_kpi)}</b> · {inline(it["metric"])}</p>' if it.get("metric") else "")
                        + (f'<p style="font-size:17px;color:var(--muted);margin-top:4px">{inline(it["owner"])}</p>' if it.get("owner") else "")
                        + "</article>")
        line = f'<span aria-hidden="true" class="m-gx" style="--d:{ctx.delay}ms;position:absolute;left:13px;right:0;top:12px;height:3px;background:var(--line);transform-origin:0 50%"></span>'
        big = roomy(ctx, _est_h([{"title": it["action"], "text": (it.get("why") or "") + " " + (it.get("metric") or "")} for it in items], ctx.w / n - 40, 26, 19) / n + 80)
        return Rendered(f'<div class="{"roomy" if big else ""}" style="display:flex;align-items:center;height:100%"><div style="position:relative;width:100%;display:grid;grid-template-columns:repeat({n},minmax(0,1fr));gap:36px">{line}{"".join(cols)}</div></div>', [], {})
    cards_ = []
    for i, it in enumerate(items):
        d = stagger(i, n, ctx.delay + 100, 500)
        parts = [f'<span class="num-big">{i + 1:02d}</span><h3>{inline(it["action"])}</h3>']
        if it.get("why"):
            parts.append(f'<p>{inline(it["why"])}</p>')
        if it.get("impact"):
            parts.append(f'<span class="lab">{esc(ctx.t("Effet attendu", "Expected effect"))}</span><p style="color:var(--text)">{inline(it["impact"])}</p>')
        meta = " · ".join(x for x in [it.get("owner"), it.get("timing")] if x)
        if it.get("metric") or meta:
            parts.append(f'<div class="foot"><span class="lab" style="margin:0">{esc(lab_kpi)}</span><span>{inline(it.get("metric", ""))}</span>'
                         + (f'<span style="font-size:16px;color:var(--muted)">{inline(meta)}</span>' if meta else "") + "</div>")
        top = " top" if data.get("accentTop", True) else ""
        cards_.append(f'<article class="card{top}" {motion("m-rev", d)}>{"".join(parts)}</article>')
    big = roomy(ctx, max(_est_h([{"title": it["action"], "text": (it.get("why") or "") + " " + (it.get("metric") or "")}], ctx.w / n - 60, 25, 19) for it in items) + 110)
    return Rendered(f'<div class="cards{" roomy" if big else ""}" style="--n:{n}">{"".join(cards_)}</div>', [], {})


def _check_reco(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "items", path, list, iss)
    if iss:
        return iss
    for i, it in enumerate(data["items"]):
        p = f"{path}.items[{i}]"
        check_text(it.get("action"), f"{p}.action", iss, 60, required=True)
        check_text(it.get("why"), f"{p}.why", iss, 160)
        check_text(it.get("metric"), f"{p}.metric", iss, 70)
        if isinstance(it.get("impact"), (int, float)):
            iss.append(Issue("error", "evidence", "impact chiffré non sourcé : utiliser un texte qualitatif", f"{p}.impact"))
    if len(data["items"]) > 5:
        iss.append(Issue("error", "density", "Plus de 5 recommandations", f"{path}.items"))
    return iss


REGISTRY["recommendations"].check = _check_reco


# =========================================================================== device mockups
def _screen_items(items: list, ctx: Ctx, delay: int) -> str:
    out = []
    for i, it in enumerate(items):
        t = it.get("type", "text")
        d = ctx.delay + delay + i * 90
        m = motion("m-rev", d)
        if t == "card":
            badge = f'<span class="b">{inline(it["badge"])}</span>' if it.get("badge") else ""
            out.append(f'<div class="it" {m}>' + (f'<span class="k">{inline(it["kicker"])}</span>' if it.get("kicker") else "")
                       + f'<span class="t">{inline(it.get("title", ""))}{badge}</span>' + (f'<span class="k">{inline(it["sub"])}</span>' if it.get("sub") else "") + "</div>")
        elif t == "field":
            out.append(f'<div class="fld" {m}><span class="k">{inline(it.get("label", ""))}</span><span class="v">{inline(it.get("value", ""))}</span></div>')
        elif t == "row":
            tone = {"positive": "pos", "accent": "acc"}.get(it.get("tone", ""), "")
            out.append(f'<div class="row" {m}><span>{inline(it.get("label", ""))}</span><b class="{tone}">{inline(it.get("value", ""))}</b></div>')
        elif t == "button":
            out.append(f'<div class="btn{" pos" if it.get("tone") == "positive" else ""}" {m}>{inline(it.get("label", ""))}</div>')
        elif t == "chips":
            act = set(it.get("active") or [])
            out.append(f'<div class="chips" {m}>' + "".join(f'<span class="{"on" if k in act else ""}">{inline(c)}</span>' for k, c in enumerate(it.get("items", []))) + "</div>")
        elif t == "meter":
            val = max(0, min(100, float(it.get("value", 0))))
            out.append(f'<div class="fld" {m}><span class="k">{inline(it.get("label", ""))}</span><div class="meter"><i class="m-gx" style="--w:{r(val)}%;--d:{d + 200}ms"></i></div></div>')
        elif t == "big":
            out.append(f'<div class="big" {m}>{inline(it.get("value", ""))}</div>')
        elif t == "kpis":
            out.append(f'<div class="grid" style="--n:{len(it.get("items", []))}" {m}>' + "".join(
                f'<div class="it"><span class="k">{inline(k.get("label", ""))}</span><span class="t">{inline(k.get("value", ""))}</span></div>' for k in it.get("items", [])) + "</div>")
        elif t == "spacer":
            out.append('<div style="flex:1"></div>')
        else:
            out.append(f'<p class="txt" {m}>{inline(it.get("text", ""))}</p>')
    return "".join(out)


@component(Spec(
    name="device", family="Maquette produit", variants=["phone", "browser"],
    doc="Maquette téléphone ou navigateur composée de primitives (card, field, row, button, chips, meter, big, kpis, text). "
        "Toujours légendée « maquette illustrative » : jamais présentée comme une capture réelle.",
    example={"screen": {"title": "Panier", "meta": "1 article", "items": [
        {"type": "card", "kicker": "Commande", "title": "Abonnement Pro", "badge": "49 €"},
        {"type": "row", "label": "Total", "value": "49 €"}, {"type": "button", "label": "Payer"}]}}))
def device(data: dict, ctx: Ctx) -> Rendered:
    sc = data["screen"]
    light = sc.get("theme") == "light"
    head = (f'<div class="hd">{inline(sc.get("title", ""))}' + (f'<small>{inline(sc["meta"])}</small>' if sc.get("meta") else "") + "</div>")
    caption = data.get("caption", ctx.t("Maquette illustrative, pas une capture réelle", "Illustrative mock-up, not a real screenshot"))
    cap = f'<p class="mock-note">{inline(caption)}</p>' if caption else ""
    if ctx.variant == "browser":
        url = sc.get("url", "app.example")
        html = (f'<div class="device" {motion("m-rev", ctx.delay)} style="width:100%"><div class="browser" style="--bw:{int(ctx.w)}px">'
                f'<div class="bar"><i></i><i></i><i></i><span>{esc(url)}</span></div>'
                f'<div class="scr">{head}{_screen_items(sc.get("items", []), ctx, 250)}</div></div>{cap}</div>')
        return Rendered(html, [], {})
    ph = int(max(420, min(ctx.h - (34 if cap else 0), 660)))
    pw = int(ph * 0.5)
    html = (f'<div class="device" {motion("m-rev", ctx.delay)}><div class="phone" style="--ph:{ph}px;--pw:{pw}px">'
            f'<div class="scr{" light" if light else ""}">{head}{_screen_items(sc.get("items", []), ctx, 250)}</div></div>{cap}</div>')
    return Rendered(html, [], {"phone": [pw, ph]})


def _check_device(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "screen", path, dict, iss)
    if iss:
        return iss
    items = data["screen"].get("items", [])
    ok = {"card", "field", "row", "button", "chips", "meter", "big", "kpis", "text", "spacer"}
    for i, it in enumerate(items):
        if it.get("type") == "chips" and "active" in it and not isinstance(it["active"], list):
            iss.append(Issue("error", "type", "chips.active doit être une liste d'index, ex. [0]", f"{path}.screen.items[{i}].active"))
        if it.get("type", "text") not in ok:
            iss.append(Issue("error", "value", f"Primitive d'écran inconnue {it.get('type')!r}", f"{path}.screen.items[{i}].type"))
        for k in ("title", "label", "value", "text", "kicker", "sub", "badge"):
            check_text(it.get(k) if isinstance(it.get(k), str) else None, f"{path}.screen.items[{i}].{k}", iss, 60)
    if len(items) > 9:
        iss.append(Issue("error", "density", "Plus de 9 éléments d'écran", f"{path}.screen.items"))
    if data.get("caption", "x") == "":
        iss.append(Issue("warning", "evidence", "Maquette sans mention illustrative", f"{path}.caption"))
    return iss


REGISTRY["device"].check = _check_device


# =========================================================================== image
DATA_URI = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=\s]+)$")
MAX_IMAGE_BYTES = 3_000_000


@component(Spec(
    name="image", family="Image sourcée", variants=["cover", "contain"],
    doc="Image raster intégrée (data URI png/jpeg/webp/gif ≤ 3 Mo ; le CLI convertit `file:chemin` relatif au brief). "
        "Texte alternatif et crédit obligatoires. SVG externe interdit : utiliser `svg`.",
    example={"src": "file:assets/photo.jpg", "alt": "Description", "credit": "Photo : auteur, licence"}))
def image(data: dict, ctx: Ctx) -> Rendered:
    fit = "cover" if ctx.variant == "cover" else "contain"
    cap = f'<p class="mock-note" style="margin-top:8px">{inline(data["credit"])}</p>' if data.get("credit") else ""
    return Rendered(f'<figure {motion("m-fade", ctx.delay)} style="display:flex;flex-direction:column;height:100%;margin:0">'
                    f'<img src="{esc(data["src"])}" alt="{esc(plain(data["alt"]))}" style="flex:1;min-height:0;width:100%;object-fit:{fit};border-radius:var(--radius)">{cap}</figure>', [], {})


def _check_image(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    src = data.get("src", "")
    check_text(data.get("alt"), f"{path}.alt", iss, 200, required=True)
    if not data.get("credit"):
        iss.append(Issue("error", "evidence", "Crédit/licence de l'image requis", f"{path}.credit"))
    m = DATA_URI.match(src or "")
    if not m:
        iss.append(Issue("error", "security", "src doit être un data URI image (png/jpeg/webp/gif) ; aucune URL réseau", f"{path}.src",
                         suggestion="Avec le CLI : \"src\": \"file:assets/image.png\" (chemin relatif au brief)."))
    else:
        try:
            raw = base64.b64decode(re.sub(r"\s", "", m.group(2)), validate=True)
            if len(raw) > MAX_IMAGE_BYTES:
                iss.append(Issue("error", "size", f"Image de {len(raw) // 1024} Ko > 3 Mo", f"{path}.src"))
            sig = {"png": b"\x89PNG", "jpeg": b"\xff\xd8", "gif": b"GIF8", "webp": b"RIFF"}[m.group(1)]
            if not raw.startswith(sig):
                iss.append(Issue("error", "security", "Contenu de l'image incohérent avec son type MIME", f"{path}.src"))
        except Exception:
            iss.append(Issue("error", "security", "Base64 invalide", f"{path}.src"))
    return iss


REGISTRY["image"].check = _check_image


# =========================================================================== custom SVG (sanitised)
SVG_NS = "http://www.w3.org/2000/svg"
ALLOWED_TAGS = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan",
                "defs", "linearGradient", "radialGradient", "stop", "marker", "title", "desc", "clipPath", "use", "symbol"}
ALLOWED_ATTRS = {"viewBox", "d", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "points",
                 "fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap", "stroke-linejoin", "opacity",
                 "fill-opacity", "stroke-opacity", "transform", "font-size", "font-weight", "text-anchor",
                 "dominant-baseline", "letter-spacing", "id", "offset", "stop-color", "stop-opacity", "gradientUnits",
                 "gradientTransform", "fx", "fy", "markerWidth", "markerHeight", "refX", "refY", "orient", "markerUnits",
                 "marker-start", "marker-end", "marker-mid", "clip-path", "href", "preserveAspectRatio", "class",
                 "fill-rule", "clip-rule", "font-style", "pathLength", "data-m", "data-d"}
SAFE_PAINT = re.compile(r"^(none|currentColor|transparent|#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,20}|var\(--[a-zA-Z0-9]+\)|url\(#[A-Za-z][\w-]*\)|rgba?\([\d.,\s%]+\))$")
SAFE_CLASS = re.compile(r"^(m-[a-z]{2,6})( m-[a-z]{2,6})*$")


def sanitize_svg(src: str, prefix: str) -> tuple[str, list[str]]:
    """Return sanitised SVG markup with ids prefixed, or raise ValueError listing violations."""
    problems: list[str] = []
    if len(src) > 200_000:
        raise ValueError("SVG > 200 Ko")
    if re.search(r"<!DOCTYPE|<!ENTITY", src, re.I):
        raise ValueError("DOCTYPE/ENTITY interdits")
    try:
        root = ET.fromstring(src)
    except ET.ParseError as e:
        raise ValueError(f"SVG invalide : {e}")
    ids = {}
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ALLOWED_TAGS:
            problems.append(f"balise interdite <{tag}>")
        for k in list(el.attrib):
            name = k.split("}")[-1]
            v = el.attrib[k]
            if name.lower().startswith("on") or name not in ALLOWED_ATTRS:
                problems.append(f"attribut interdit {name} sur <{tag}>")
                continue
            if name in ("fill", "stroke", "stop-color", "clip-path", "marker-start", "marker-end", "marker-mid") and not SAFE_PAINT.match(v.strip()):
                problems.append(f"valeur interdite {name}={v!r}")
            if name == "href" and not v.startswith("#"):
                problems.append(f"lien externe interdit {v!r}")
            if name == "class" and not SAFE_CLASS.match(v):
                problems.append(f"classe non autorisée {v!r} (seules les primitives m-*)")
            if name == "id":
                ids[v] = f"{prefix}-{v}"
    if problems:
        raise ValueError("; ".join(sorted(set(problems))))
    if root.tag.split("}")[-1] != "svg" or "viewBox" not in root.attrib:
        raise ValueError("racine <svg> avec viewBox requise")
    for el in root.iter():
        el.tag = el.tag.split("}")[-1]
        new = {}
        for k, v in el.attrib.items():
            name = k.split("}")[-1]
            if name == "id":
                v = ids[v]
            elif name == "href" and v[1:] in ids:
                v = "#" + ids[v[1:]]
            else:
                for old, nw in ids.items():
                    v = v.replace(f"url(#{old})", f"url(#{nw})")
            new[name] = v
        el.attrib.clear()
        el.attrib.update(new)
    root.set("preserveAspectRatio", root.get("preserveAspectRatio", "xMidYMid meet"))
    root.set("role", "img")
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    ET.register_namespace("", SVG_NS)
    out = ET.tostring(root, encoding="unicode", short_empty_elements=True)
    out = re.sub(r'\sxmlns(:\w+)?="[^"]*"', "", out)
    return out, []


@component(Spec(
    name="svg", family="Visuel sur mesure", variants=["contain"],
    doc="Liberté créative : SVG fourni par le modèle, assaini (liste blanche de balises/attributs, pas de script, "
        "d'événement, de foreignObject ni d'URL externe), ids préfixés, dimensionné par la zone. Utiliser "
        "var(--accent), var(--text)… pour rester dans la palette ; classes de mouvement m-* autorisées.",
    example={"svg": '<svg viewBox="0 0 400 200"><circle cx="100" cy="100" r="60" fill="var(--accent)"/><text x="200" y="110" font-size="28">Concept</text></svg>',
             "alt": "Schéma conceptuel"}))
def svg_custom(data: dict, ctx: Ctx) -> Rendered:
    out, _ = sanitize_svg(data["svg"], ctx.uid("svg"))
    out = out.replace("<svg", f'<svg aria-label="{esc(plain(data["alt"]))}"', 1)
    return Rendered(f'<div class="viz" {motion("m-fade", ctx.delay)} style="height:100%">{out}</div>', [], {})


def _check_svg(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    check_text(data.get("alt"), f"{path}.alt", iss, 200, required=True)
    if not isinstance(data.get("svg"), str):
        iss.append(Issue("error", "missing", "svg (texte) requis", f"{path}.svg"))
        return iss
    try:
        sanitize_svg(data["svg"], "chk")
    except ValueError as e:
        iss.append(Issue("error", "security", f"SVG refusé : {e}", f"{path}.svg"))
    return iss


REGISTRY["svg"].check = _check_svg
