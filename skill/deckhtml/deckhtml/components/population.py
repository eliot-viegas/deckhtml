"""Population / waffle and the ML evidence family (confusion matrix, cross-validation)."""
from __future__ import annotations

import math

from ..util import Issue, Rendered, Rng, esc, fmt_number, inline, largest_remainder, plain, r, seed_from
from .base import (REGISTRY, Ctx, Spec, big_value, check_text, component, finite, motion, need, stagger,
                   svg_open, text, tspans, vfmt, wrap)

SHAPES = ["circle", "circle", "diamond", "square"]


def _dot(shape: str, cx: float, cy: float, rad: float, fill: str, attrs: str) -> str:
    if shape == "diamond":
        k = rad * 1.25
        return f'<path {attrs} d="M{r(cx)},{r(cy - k)} L{r(cx + k)},{r(cy)} L{r(cx)},{r(cy + k)} L{r(cx - k)},{r(cy)} Z" fill="{fill}"/>'
    if shape == "square":
        return f'<rect {attrs} x="{r(cx - rad)}" y="{r(cy - rad)}" width="{r(2 * rad)}" height="{r(2 * rad)}" rx="1.5" fill="{fill}"/>'
    return f'<circle {attrs} cx="{r(cx)}" cy="{r(cy)}" r="{r(rad)}" fill="{fill}"/>'


# =========================================================================== waffle
@component(Spec(
    name="waffle", family="Population / waffle", p0=True, numeric=True, variants=["scatter", "ordered"],
    doc="Population en points. Allocation entière exacte par plus forts restes ; si un point représente un "
        "nombre non entier d'individus, la légende l'annonce (≈). Idéal en motif d'ouverture/clôture : "
        "même population, autre état.",
    limits={"dots": 400, "categories": 4},
    example={"total": 4000, "dots": 200, "unitLabel": "membres",
             "categories": [{"label": "Partis", "value": 1061, "color": "accent"}, {"label": "Restés", "value": 2939}],
             "headline": {"value": 26.5, "decimals": 1, "unit": "%", "label": "des 4 000 membres sont partis en un mois"}}))
def waffle(data: dict, ctx: Ctx) -> Rendered:
    total = int(data["total"])
    cats = [dict(c) for c in data["categories"]]
    s = sum(c["value"] for c in cats)
    if s < total:
        cats.append({"label": data.get("restLabel") or ctx.t("Autres", "Other"), "value": total - s, "color": "track", "_rest": True})
    dots = int(data.get("dots") or (total if total <= 240 else 200))
    counts = largest_remainder([c["value"] for c in cats], dots)
    per = total / dots
    exact = abs(per - round(per)) < 1e-9
    warn: list[Issue] = []
    if not exact:
        warn.append(Issue("info", "approximation", f"1 point ≈ {per:.2f} individus : légende marquée ≈", "$"))
    # colours: explicit token, else first category accent, last/rest neutral
    palette = {"accent": "var(--accent)", "positive": "var(--positive)", "negative": "var(--negative)",
               "text": "var(--s2)", "track": "var(--track)", "muted": "var(--soft)", "s3": "var(--s3)"}
    for i, c in enumerate(cats):
        c["_fill"] = palette.get(c.get("color") or ("accent" if i == 0 else "track"), "var(--track)")
        c["_neutral"] = c["_fill"] == "var(--track)"
    assign = []
    for i, c in enumerate(cats):
        assign += [i] * counts[i]
    if data.get("arrangement", ctx.variant) != "ordered":
        neutral = [k for k in assign if cats[k]["_neutral"]]
        marked = [k for k in assign if not cats[k]["_neutral"]]
        rng = Rng(seed_from(ctx.slide_id, "waffle", data.get("seed", 0)))
        pos = rng.shuffle(list(range(dots)))
        grid = [None] * dots
        for k, p in zip(marked + neutral, pos):
            grid[p] = k
        assign = grid
    head_h = 0
    head = ""
    hd = data.get("headline")
    if isinstance(hd, dict):
        val = big_value(hd, ctx, ctx.delay) if finite(hd.get("value")) else inline(hd.get("text", ""))
        tone = hd.get("tone", "accent")
        col = {"accent": "var(--accentText)", "positive": "var(--positiveText)", "text": "var(--text)"}.get(tone, "var(--accentText)")
        size = int(hd.get("size", 92))
        head = (f'<div class="insight" style="height:auto;gap:8px;margin-bottom:22px"><div class="v" style="--iv:{size}px;color:{col}">{val}</div>'
                f'<div class="t">{inline(hd.get("label", ""))}</div></div>')
        head_h = size * 0.92 + 30 + 22 + 28 * max(1, math.ceil(len(plain(hd.get("label", ""))) / 48))
    leg_h = 44
    aw, ah = ctx.w, max(80, ctx.h - head_h - leg_h)
    cols = int(data.get("cols") or max(5, round(math.sqrt(dots * aw / ah))))
    cols = min(cols, dots)
    rows = math.ceil(dots / cols)
    cell = min(aw / cols, ah / rows)
    rad = cell * 0.36
    W, H = cols * cell, rows * cell
    out = [svg_open(ctx, W, H, ", ".join(f"{plain(c['label'])} {fmt_number(c['value'], 0, ctx.lang)}" for c in cats),
                    natural=True)]
    order = Rng(seed_from(ctx.slide_id, "order")).shuffle(list(range(dots)))
    rank = {p: k for k, p in enumerate(order)}
    for p, k in enumerate(assign):
        c = cats[k]
        cx, cy = (p % cols + 0.5) * cell, (p // cols + 0.5) * cell
        shape = "circle" if c["_neutral"] else SHAPES[min(k, 3)]
        if c["_neutral"]:
            attrs = motion("m-fade", ctx.delay + 60)
            out.append(_dot("circle", cx, cy, rad * 0.86, c["_fill"], attrs))
        else:
            d = ctx.delay + 200 + int(900 * rank[p] / dots)
            attrs = f'class="m-state" style="--d:{min(d, 1200)}ms"'
            out.append(_dot(shape, cx, cy, rad, c["_fill"], attrs))
    out.append("</svg>")
    unit_label = data.get("unitLabel") or ctx.t("individus", "people")
    per_txt = fmt_number(per, 0 if exact else 1, ctx.lang)
    leg = []
    for k, c in enumerate(cats):
        shape_cls = "dot" if c["_neutral"] or SHAPES[min(k, 3)] == "circle" else ""
        style = "transform:rotate(45deg);" if (not c["_neutral"] and SHAPES[min(k, 3)] == "diamond") else ""
        cnt = f' <b class="num" style="color:var(--text)">{esc(fmt_number(c["value"], 0, ctx.lang))}</b>' if data.get("legendCounts", True) else ""
        leg.append(f'<span><i class="{shape_cls}" style="{style}background:{c["_fill"]}"></i>{inline(c["label"])}{cnt}</span>')
    leg.append(f'<span>{"1 " + ctx.t("point", "dot")} {"=" if exact else "≈"} {esc(per_txt)} {esc(unit_label)}</span>')
    html = (f'<div class="waffle" style="display:flex;flex-direction:column;height:100%;justify-content:center">{head}'
            f'<div style="flex:0 1 auto;min-height:0;display:flex;justify-content:flex-start">{"".join(out)}</div>'
            f'<div class="legend">{"".join(leg)}</div></div>')
    return Rendered(html, warn, {"counts": counts, "dots": dots, "perDot": per, "exact": exact})


def _check_waffle(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "total", path, (int, float), iss)
    need(data, "categories", path, list, iss)
    if iss:
        return iss
    if not finite(data["total"]) or data["total"] <= 0 or int(data["total"]) != data["total"]:
        iss.append(Issue("error", "value", "total doit être un entier positif", f"{path}.total"))
        return iss
    s = 0
    for i, c in enumerate(data["categories"]):
        p = f"{path}.categories[{i}]"
        if not finite(c.get("value")) or c["value"] < 0:
            iss.append(Issue("error", "value", "Effectif de catégorie invalide", f"{p}.value"))
        else:
            s += c["value"]
        check_text(c.get("label"), f"{p}.label", iss, 32, required=True)
    if s > data["total"] + 1e-9:
        iss.append(Issue("error", "arithmetic", f"Somme des catégories {s:g} > total {data['total']:g}", f"{path}.categories"))
    elif s < data["total"] and not data.get("restLabel"):
        iss.append(Issue("error", "arithmetic", f"Somme {s:g} < total {data['total']:g} : préciser restLabel pour le reste",
                         f"{path}.restLabel"))
    dots = data.get("dots")
    if dots is not None and (not isinstance(dots, int) or not 4 <= dots <= 400):
        iss.append(Issue("error", "value", "dots doit être un entier entre 4 et 400", f"{path}.dots"))
    if len(data["categories"]) > 4:
        iss.append(Issue("error", "density", "Au plus 4 catégories", f"{path}.categories"))
    return iss


REGISTRY["waffle"].check = _check_waffle


# =========================================================================== confusion matrix
CELL_LABELS = {
    "fr": {"tn": "Vrais négatifs", "fp": "Faux positifs", "fn": "Faux négatifs", "tp": "Vrais positifs"},
    "en": {"tn": "True negatives", "fp": "False positives", "fn": "False negatives", "tp": "True positives"},
}
METRIC_NAMES = {"accuracy": ("Exactitude", "Accuracy"), "precision": ("Précision", "Precision"),
                "recall": ("Rappel", "Recall"), "specificity": ("Spécificité", "Specificity"), "f1": ("F1", "F1")}


def cm_metrics(tn: float, fp: float, fn: float, tp: float) -> dict[str, float | None]:
    n = tn + fp + fn + tp
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    spec = tn / (tn + fp) if tn + fp else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
    return {"accuracy": (tp + tn) / n if n else None, "precision": prec, "recall": rec, "specificity": spec, "f1": f1, "n": n}


def _one_matrix(m: dict, data: dict, ctx: Ctx, cell: float, delay: int) -> str:
    lab = data.get("labels") or [ctx.t("Négatif", "Negative"), ctx.t("Positif", "Positive")]
    cl = {**CELL_LABELS["fr" if ctx.fr else "en"], **(data.get("cellLabels") or {})}
    rows_pred = data.get("orientation", "rows-predicted") == "rows-predicted"
    a_ = ctx.t("Réel", "Actual")
    p_ = ctx.t("Prédit", "Pred.")
    # grid[row][col] = key
    if rows_pred:
        grid = [["tn", "fn"], ["fp", "tp"]]
        col_head = [f"{a_} : {lab[0]}", f"{a_} : {lab[1]}"]
        row_head = [f"{p_} : {lab[0]}", f"{p_} : {lab[1]}"]
    else:
        grid = [["tn", "fp"], ["fn", "tp"]]
        col_head = [f"{p_} : {lab[0]}", f"{p_} : {lab[1]}"]
        row_head = [f"{a_} : {lab[0]}", f"{a_} : {lab[1]}"]
    cls = {"tn": "ok", "tp": "ok strong", "fn": "err", "fp": "err soft"}
    hw = 128
    parts = [f'<div class="cm" style="grid-template-columns:{hw}px {cell}px {cell}px;grid-template-rows:auto {cell * .78}px {cell * .78}px;--cmv:{int(min(56, cell * .27))}px">',
             "<span></span>"] + [f'<span class="ax">{esc(h)}</span>' for h in col_head]
    k = 0
    for ri in range(2):
        parts.append(f'<span class="rl">{esc(row_head[ri])}</span>')
        for ci in range(2):
            key = grid[ri][ci]
            v = m[key]
            parts.append(f'<div class="cell {cls[key]}" {motion("m-pop", delay + 120 * k)}><b>{esc(fmt_number(v, 0, ctx.lang))}</b>'
                         f'<span>{esc(cl[key])}</span></div>')
            k += 1
    parts.append("</div>")
    return "".join(parts)


def _metric_line(m: dict, data: dict, ctx: Ctx) -> str:
    met = cm_metrics(m["tn"], m["fp"], m["fn"], m["tp"])
    names = data.get("metrics") or ["accuracy", "precision", "recall"]
    items = []
    for k in names:
        v = met.get(k)
        if v is None:
            continue
        nm = METRIC_NAMES[k][0 if ctx.fr else 1]
        items.append(f'<span>{esc(nm)} <b>{esc(vfmt(v * 100, ctx, 1, "%"))}</b></span>')
    return f'<div class="cm-stats">{"".join(items)}</div>'


@component(Spec(
    name="confusion", family="Matrice de confusion", p0=True, numeric=True, variants=["single", "side-by-side"],
    doc="Matrice 2×2 avec orientation explicite (rows-predicted par défaut) et métriques recalculées "
        "(exactitude, précision, rappel, spécificité, F1). Aucune AUC n'est dérivable d'une matrice.",
    example={"labels": ["Reste", "Part"], "tn": 90, "fp": 20, "fn": 10, "tp": 80, "metrics": ["accuracy", "precision", "recall"]}))
def confusion(data: dict, ctx: Ctx) -> Rendered:
    mats = data.get("matrices") or [data]
    n = len(mats)
    cell = min((ctx.w / n - 128 - 40) / 2, (ctx.h - 130) / (2 * .78))
    cell = max(90, min(cell, 190))
    blocks = []
    metrics = []
    for i, m in enumerate(mats):
        head = ""
        if m.get("name"):
            pill = (f'<span class="pill">{esc(ctx.t("Retenu", "Selected"))}</span>' if m.get("selected") else "")
            head = f'<div class="cm-head"><h3>{inline(m["name"])}</h3>{pill}</div>'
        blocks.append(f'<div class="cm-wrap" style="justify-content:center">{head}{_one_matrix(m, data, ctx, cell, ctx.delay + 150 + 250 * i)}{_metric_line(m, data, ctx)}</div>')
        metrics.append(cm_metrics(m["tn"], m["fp"], m["fn"], m["tp"]))
    html = f'<div style="display:grid;grid-template-columns:repeat({n},minmax(0,1fr));gap:40px;height:100%;align-items:center">{"".join(blocks)}</div>'
    return Rendered(html, [], {"metrics": metrics})


def _check_confusion(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    mats = data.get("matrices") or [data]
    if not isinstance(mats, list):
        return [Issue("error", "type", "matrices doit être une liste", f"{path}.matrices")]
    for i, m in enumerate(mats):
        p = f"{path}.matrices[{i}]" if data.get("matrices") else path
        for k in ("tn", "fp", "fn", "tp"):
            v = m.get(k)
            if not finite(v) or v < 0 or int(v) != v:
                iss.append(Issue("error", "value", f"{k} doit être un entier ≥ 0", f"{p}.{k}"))
        if not iss and finite(m.get("total")) and m["total"] != sum(m[k] for k in ("tn", "fp", "fn", "tp")):
            iss.append(Issue("error", "arithmetic", "total ≠ TN+FP+FN+TP", f"{p}.total"))
    if data.get("orientation", "rows-predicted") not in ("rows-predicted", "rows-actual"):
        iss.append(Issue("error", "value", "orientation : rows-predicted ou rows-actual", f"{path}.orientation"))
    for k in data.get("metrics") or []:
        if k not in METRIC_NAMES:
            iss.append(Issue("error", "value", f"Métrique inconnue {k!r} (AUC non calculable depuis une matrice)", f"{path}.metrics"))
    if len(mats) > 2:
        iss.append(Issue("error", "density", "Au plus 2 matrices côte à côte", path))
    return iss


REGISTRY["confusion"].check = _check_confusion


# =========================================================================== cross-validation
@component(Spec(
    name="crossval", family="Validation croisée", p0=True, variants=["matrix", "pipeline"],
    doc="k-fold standard : à chaque itération un seul pli de test, k−1 plis d'entraînement. "
        "Pas de représentation de validation imbriquée (utiliser `flow`).",
    example={"k": 10, "stratified": True, "notes": ["Chaque membre est testé exactement une fois"]}))
def crossval(data: dict, ctx: Ctx) -> Rendered:
    k = int(data["k"])
    w = ctx.w
    notes = data.get("notes") or []
    notes_h = 46 * len(notes) + (14 if notes else 0)
    if ctx.variant == "pipeline":
        h = max(200, ctx.h - notes_h)
        out = [svg_open(ctx, w, h, f"{k}-fold cross-validation pipeline")]
        bx_w = (w - 3 * 60) / 4
        steps = [ctx.t(f"Découper en {k} plis", f"Split into {k} folds") + (ctx.t(" stratifiés", " (stratified)") if data.get("stratified") else ""),
                 ctx.t(f"Entraîner sur {k - 1} plis", f"Train on {k - 1} folds"),
                 ctx.t("Évaluer sur le pli restant", "Score the held-out fold"),
                 ctx.t(f"Moyenne des {k} scores", f"Average the {k} scores")]
        cy = h * 0.45
        for i, st in enumerate(steps):
            x = i * (bx_w + 60)
            d = ctx.delay + 150 + i * 180
            fill = "var(--accent)" if i == 2 else ("var(--inverse)" if i == 3 else "var(--surface)")
            tc = "var(--accentOn)" if i == 2 else ("var(--inverseText)" if i == 3 else "var(--text)")
            out.append(f'<g {motion("m-rev", d)}><rect x="{r(x)}" y="{r(cy - 60)}" width="{r(bx_w)}" height="120" rx="12" fill="{fill}" stroke="var(--line)"/>'
                       + tspans(x + bx_w / 2, cy, wrap(st, 20, bx_w - 30, True, 3), 20, anchor="middle", weight=700, fill=tc) + "</g>")
            if i < 3:
                ax = x + bx_w
                out.append(f'<path {motion("m-draw", d + 120)} pathLength="1" d="M{r(ax + 8)},{r(cy)} H{r(ax + 50)}" stroke="var(--text)" stroke-width="2" fill="none" marker-end="url(#{ctx.slide_id}-cvarrow)"/>')
        loop_y = cy + 100
        x1, x2 = bx_w + 60 + bx_w / 2, 2 * (bx_w + 60) + bx_w / 2
        out.append(f'<path {motion("m-draw", ctx.delay + 900)} pathLength="1" d="M{r(x2)},{r(cy + 62)} V{r(loop_y)} H{r(x1)} V{r(cy + 70)}" stroke="var(--accent)" stroke-width="2.5" fill="none" stroke-dasharray="1 0" marker-end="url(#{ctx.slide_id}-cvarrow2)"/>')
        out.append(text((x1 + x2) / 2, loop_y + 30, ctx.t(f"× {k} itérations : le pli de test tourne", f"× {k} iterations: the test fold rotates"), 18, "middle", 700, fill="var(--accentText)"))
        out.append(f'<defs><marker id="{ctx.slide_id}-cvarrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--text)"/></marker>'
                   f'<marker id="{ctx.slide_id}-cvarrow2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker></defs>')
        out.append("</svg>")
        svg = '<div class="viz" style="flex:1;min-height:0">' + "".join(out) + "</div>"
    else:
        show = list(range(k)) if k <= 5 else [0, 1, 2, None, k - 1]
        h = max(160, ctx.h - notes_h - 40)
        lw = 92
        gap = 6
        cw = (w - lw - gap * (k - 1)) / k
        rh = min(42, (h - 10) / len(show) - 12)
        out = [svg_open(ctx, w, len(show) * (rh + 12), f"{k}-fold cross-validation", natural=True)]
        for row, fi in enumerate(show):
            y = row * (rh + 12)
            if fi is None:
                out.append(text(lw / 2 - 30, y + rh / 2, "⋮", 22, "start", 700, fill="var(--muted)", baseline="middle"))
                continue
            out.append(text(0, y + rh / 2, ctx.t(f"Pli {fi + 1}", f"Fold {fi + 1}"), 17, "start", 600, fill="var(--muted)", baseline="middle"))
            for c in range(k):
                x = lw + c * (cw + gap)
                test = c == fi
                d = ctx.delay + 120 + row * 140
                out.append(f'<rect {motion("m-pop" if test else "m-fade", d + (200 if test else 0))} x="{r(x)}" y="{r(y)}" width="{r(cw)}" height="{r(rh)}" rx="4" '
                           f'fill="{"var(--accent)" if test else "var(--track)"}"/>')
        out.append("</svg>")
        legend_html = (f'<div class="legend"><span><i style="background:var(--track)"></i>{esc(ctx.t(f"Entraînement : {k - 1} plis", f"Training: {k - 1} folds"))}</span>'
                       f'<span><i style="background:var(--accent)"></i>{esc(ctx.t("Test : 1 pli (tourne)", "Test: 1 fold (rotates)"))}</span></div>')
        svg = "".join(out) + legend_html
    notes_html = ""
    if notes:
        notes_html = '<ul class="text" style="height:auto;gap:10px;margin-top:18px">' + "".join(
            f'<li style="font-size:19px" {motion("m-rev", ctx.delay + 700 + 100 * i)}>{inline(n)}</li>' for i, n in enumerate(notes)) + "</ul>"
    return Rendered(f'<div style="display:flex;flex-direction:column;justify-content:center;height:100%">{svg}{notes_html}</div>', [], {"k": k})


def _check_crossval(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    k = data.get("k")
    if not isinstance(k, int) or isinstance(k, bool) or not 2 <= k <= 20:
        iss.append(Issue("error", "value", "k doit être un entier entre 2 et 20", f"{path}.k"))
    if data.get("nested"):
        iss.append(Issue("error", "scope", "Validation imbriquée non représentée par ce composant", f"{path}.nested",
                         suggestion="Utiliser le composant flow pour la boucle externe/interne."))
    for i, n in enumerate(data.get("notes") or []):
        check_text(n, f"{path}.notes[{i}]", iss, 110)
    if len(data.get("notes") or []) > 4:
        iss.append(Issue("warning", "density", "Plus de 4 notes", f"{path}.notes"))
    return iss


REGISTRY["crossval"].check = _check_crossval
