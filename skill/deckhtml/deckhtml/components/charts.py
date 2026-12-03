"""Quantitative charts: bars (horizontal/vertical/diverging), model comparison, line,
waterfall and funnel. Geometry is computed from values; bars always start at zero."""
from __future__ import annotations

from ..util import Issue, Rendered, esc, inline, nice_ticks, plain, r, tick_decimals
from .base import (Ctx, Spec, aria_series, check_len, check_numbers, check_text, component, finite,
                   legend, motion, need, series_color, stagger, svg_open, text, text_w, tspans, vfmt, wrap)


def _highlight(values: list, spec) -> set[int]:
    if spec is None:
        return set()
    if spec == "max":
        m = max(v for v in values if finite(v))
        return {i for i, v in enumerate(values) if v == m}
    if spec == "min":
        m = min(v for v in values if finite(v))
        return {i for i, v in enumerate(values) if v == m}
    if isinstance(spec, int):
        return {spec}
    if isinstance(spec, list):
        return {i for i in spec if isinstance(i, int)}
    return set()


# =========================================================================== bars
@component(Spec(
    name="bars", family="Preuve + insight / barres", p0=True, numeric=True,
    variants=["horizontal", "vertical", "diverging"],
    doc="Barres à base zéro avec étiquettes directes. `highlight` met en accent la ou les barres qui portent le message.",
    limits={"horizontal": 12, "vertical": 10, "labelChars": 40},
    example={"labels": ["Sans outil", "Avec outil"], "values": [60, 42], "unit": "min", "highlight": 1}))
def bars(data: dict, ctx: Ctx) -> Rendered:
    labels, values = data["labels"], data["values"]
    unit, dec = data.get("unit", ""), int(data.get("decimals", 0))
    variant = ctx.variant
    if variant not in ("horizontal", "vertical", "diverging"):
        variant = "horizontal"
    if any(v < 0 for v in values):
        variant = "diverging" if variant == "horizontal" else variant
    hi = _highlight(values, data.get("highlight"))
    fmt = lambda v: vfmt(v, ctx, dec, unit, data.get("prefix", ""), signed=data.get("signed", variant == "diverging"))
    label = plain(data.get("title") or "") + " — " + aria_series(labels, values, unit, ctx, dec)
    w, h = ctx.w, ctx.h
    warn: list[Issue] = []
    n = len(values)
    if variant in ("horizontal", "diverging"):
        h = min(h, n * 118 + 10) + (22 if data.get("track") and data.get("max") else 0)
    out = [svg_open(ctx, w, h, label)]
    if variant in ("horizontal", "diverging"):
        lw = min(max(text_w(l, 18) for l in labels) + 22, w * 0.36)
        vw = max(text_w(fmt(v), 20, True) for v in values) + 16
        dmin = min(0.0, min(values))
        dmax = max(0.0, max(values), float(data.get("max") or 0))
        if dmax == dmin:
            dmax = dmin + 1
        if variant == "diverging":
            x0, x1 = lw + vw, w - vw
        else:
            x0, x1 = lw, w - vw - 8
        s = (x1 - x0) / (dmax - dmin)
        zero = x0 + (0 - dmin) * s
        rh = h / n
        if rh < 34:
            warn.append(Issue("warning", "density", f"{n} barres : lignes de {rh:.0f}px, lisibilité réduite", "$",
                              suggestion="Regrouper les petites catégories ou scinder."))
        bt = min(46, rh * 0.56)
        track = data.get("track", variant == "horizontal" and bool(data.get("max")))
        for i, (lab, v) in enumerate(zip(labels, values)):
            cy = (i + 0.5) * rh
            d = stagger(i, n, ctx.delay + 150)
            lines = wrap(lab, 18, lw - 18, max_lines=2)
            anchor_x = lw - 18 if variant == "horizontal" else zero - (vw + 8 if v >= 0 else 0) - 10
            if variant == "diverging":
                out.append(tspans(lw - 14, cy, lines, 18, anchor="end", weight=600 if i in hi else 500))
            else:
                out.append(tspans(0, cy, lines, 18, anchor="start", weight=650 if i in hi else 500))
            if track:
                out.append(f'<rect x="{r(x0)}" y="{r(cy - bt / 2)}" width="{r(x1 - x0)}" height="{r(bt)}" rx="5" fill="var(--track)"/>')
            bx = min(zero, zero + v * s)
            bw_ = abs(v) * s
            if data.get("colorBySign") == "semantic":
                fill = "var(--positive)" if v > 0 else "var(--negative)" if v < 0 else "var(--s2)"
            elif data.get("colorBySign"):
                fill = "var(--accent)" if v > 0 else "var(--s2)"
            else:
                fill = data.get("color") and f"var(--{data['color']})" or ("var(--accent)" if i in hi else "var(--s2)")
            cls = "m-gxr" if v < 0 else "m-gx"
            out.append(f'<rect {motion(cls, d)} x="{r(bx)}" y="{r(cy - bt / 2)}" width="{r(max(bw_, 1.5))}" '
                       f'height="{r(bt)}" rx="5" fill="{fill}"/>')
            vf = fmt(v)
            if variant == "diverging":
                vx, anc = (zero + v * s + 12, "start") if v >= 0 else (zero + v * s - 12, "end")
            elif track:
                vx, anc = w, "end"
            else:
                vx, anc = bx + bw_ + 12, "start"
            col = "var(--accentText)" if i in hi else None
            out.append(f'<g {motion("m-fade", d + 300)}>' + text(vx, cy, vf, 20, anc, 750, fill=col, baseline="middle") + "</g>")
        out.append(f'<line x1="{r(zero)}" y1="0" x2="{r(zero)}" y2="{r(h)}" stroke="var(--text)" stroke-width="1.5"/>'
                   if variant == "diverging" else
                   f'<line x1="{r(x0)}" y1="{r(rh * 0.5 - bt / 2 - 8)}" x2="{r(x0)}" y2="{r(h - rh * 0.5 + bt / 2 + 8)}" stroke="var(--line)" stroke-width="1.5"/>')
        if track and variant == "horizontal":
            sdec = 0 if float(dmax).is_integer() else dec
            out.append(text(x1, h - 2, ctx.t("échelle ", "scale ") + vfmt(0, ctx, 0, "") + "–" + vfmt(dmax, ctx, sdec, unit), 16, "end", 600, fill="var(--muted)"))
        tgt = data.get("target")
        if isinstance(tgt, dict) and finite(tgt.get("value")):
            tx = x0 + (tgt["value"] - dmin) * s
            out.append(f'<line x1="{r(tx)}" y1="0" x2="{r(tx)}" y2="{r(h)}" stroke="var(--text)" stroke-dasharray="5 5" stroke-width="1.5"/>')
            if tgt.get("label"):
                out.append(text(tx + 8, 12, tgt["label"], 15, "start", 600, fill="var(--muted)"))
    else:  # vertical
        top, bottom = 40, 62
        ph = h - top - bottom
        dmin = min(0.0, min(values))
        dmax = max(0.0, max(values), float(data.get("max") or 0)) or 1
        s = ph / (dmax - dmin)
        zero = top + dmax * s
        slot = w / n
        bw_ = min(110, slot * 0.58)
        if slot < 70:
            warn.append(Issue("warning", "density", f"{n} colonnes : {slot:.0f}px par catégorie", "$",
                              suggestion="Passer en barres horizontales."))
        for i, (lab, v) in enumerate(zip(labels, values)):
            cx = (i + 0.5) * slot
            d = stagger(i, n, ctx.delay + 150)
            y = zero - max(v, 0) * s
            hh = max(abs(v) * s, 1.5)
            fill = "var(--accent)" if i in hi else "var(--s2)"
            out.append(f'<rect {motion("m-gy" if v >= 0 else "m-gyr", d)} x="{r(cx - bw_ / 2)}" y="{r(y)}" width="{r(bw_)}" height="{r(hh)}" rx="4" fill="{fill}"/>')
            vy = y - 14 if v >= 0 else zero + hh + 22
            col = "var(--accentText)" if i in hi else None
            out.append(f'<g {motion("m-fade", d + 350)}>' + text(cx, vy, fmt(v), 21, "middle", 750, fill=col) + "</g>")
            out.append(tspans(cx, h - bottom + 16, wrap(lab, 17, slot - 8, max_lines=2), 17, anchor="middle", valign="top",
                              fill="var(--muted)"))
        out.append(f'<line x1="0" y1="{r(zero)}" x2="{r(w)}" y2="{r(zero)}" stroke="var(--text)" stroke-width="1.5"/>')
    out.append("</svg>")
    return Rendered("".join(out), warn, {"variant": variant, "n": n})


def _check_bars(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "labels", path, list, iss)
    need(data, "values", path, list, iss)
    if iss:
        return iss
    check_numbers(data["values"], f"{path}.values", iss)
    check_len(data["labels"], data["values"], path, "bars", iss)
    for i, l in enumerate(data["labels"]):
        check_text(l, f"{path}.labels[{i}]", iss, 40)
    if finite(data.get("max")) and all(finite(v) for v in data["values"]) and data["max"] < max(data["values"]):
        iss.append(Issue("error", "scale", "« max » est inférieur à la plus grande valeur (échelle trompeuse)", f"{path}.max"))
    if len(data["values"]) > 14:
        iss.append(Issue("error", "density", f"{len(data['values'])} barres : trop pour une slide", f"{path}.values",
                         suggestion="Garder les 8–10 principales et regrouper le reste en « Autres »."))
    return iss


from .base import REGISTRY  # noqa: E402
REGISTRY["bars"].check = _check_bars


# =========================================================================== compare
@component(Spec(
    name="compare", family="Comparaison modèles", p0=True, numeric=True, variants=["grouped", "scorecard"],
    doc="Compare des modèles/options sur des métriques. Chaque métrique déclare `better` (higher|lower) : "
        "le meilleur est calculé, jamais supposé. `grouped` exige une unité commune.",
    limits={"models": 4, "metrics": 6},
    example={"metrics": [{"name": "Rappel", "unit": "%", "better": "higher"}, {"name": "Précision", "unit": "%", "better": "higher"}],
             "models": [{"name": "Modèle A", "values": [85.7, 86.7], "selected": True}, {"name": "Modèle B", "values": [82.5, 87.1]}],
             "decimals": 1}))
def compare(data: dict, ctx: Ctx) -> Rendered:
    metrics, models = data["metrics"], data["models"]
    dec = int(data.get("decimals", 1))
    best = []
    for j, m in enumerate(metrics):
        vals = [mo["values"][j] for mo in models]
        tgt = max(vals) if m.get("better", "higher") == "higher" else min(vals)
        best.append({i for i, v in enumerate(vals) if v == tgt})
    w, h = ctx.w, ctx.h
    if ctx.variant == "scorecard":
        rows = []
        head = "".join(
            f'<th class="r">{inline(m["name"])} <span aria-hidden="true">{"↑" if m.get("better", "higher") == "higher" else "↓"}</span></th>'
            for m in metrics)
        for i, mo in enumerate(models):
            cells = []
            for j, m in enumerate(metrics):
                v = mo["values"][j]
                b = i in best[j] and len(best[j]) < len(models)
                style = ' style="color:var(--positiveText)"' if b else ""
                cells.append(f'<td class="r{" strong" if b else ""}"{style}>'
                             f'{"▲ " if b else ""}{esc(vfmt(v, ctx, int(m.get("decimals", dec)), m.get("unit", "")))}</td>')
            sel = ' class="hi"' if mo.get("selected") else ""
            rows.append(f'<tr{sel} {motion("m-rev", stagger(i, len(models), ctx.delay + 100))}><td class="strong">{inline(mo["name"])}</td>{"".join(cells)}</tr>')
        note = ctx.t("↑ plus élevé = meilleur · ↓ plus faible = meilleur · ▲ meilleur score",
                     "↑ higher is better · ↓ lower is better · ▲ best score")
        html = (f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>{esc(ctx.t("Modèle", "Model"))}</th>{head}</tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div><p class="caption tbl-note">{esc(note)}</p>')
        return Rendered(html, [], {"best": [sorted(b) for b in best]})
    # grouped vertical bars, common unit enforced by validator
    unit = metrics[0].get("unit", "")
    top, bottom, left = 58, 62, 54
    ph = h - top - bottom
    vmax = max(max(mo["values"]) for mo in models)
    ticks = nice_ticks(0, vmax, 4)
    s = ph / ticks[-1]
    pw = w - left
    gw = pw / len(metrics)
    nb = len(models)
    bw_ = min(64, gw * 0.72 / nb)
    out = [svg_open(ctx, w, h, plain(data.get("title") or "comparison"))]
    model_colors, k = [], 1
    for mo in models:
        if mo.get("selected"):
            model_colors.append("var(--accent)")
        else:
            k += 1
            model_colors.append(f"var(--s{k})" if k <= 6 else series_color(k))
    td = tick_decimals(ticks)
    for t in ticks:
        y = top + ph - t * s
        out.append(f'<line x1="{left}" y1="{r(y)}" x2="{r(w)}" y2="{r(y)}" stroke="var(--line)" stroke-width="1"/>')
        out.append(text(left - 12, y, vfmt(t, ctx, td), 16, "end", fill="var(--muted)", baseline="middle"))
    for j, m in enumerate(metrics):
        gx = left + j * gw + gw / 2
        x_start = gx - nb * bw_ / 2 - (nb - 1) * 4 / 2
        for i, mo in enumerate(models):
            v = mo["values"][j]
            x = x_start + i * (bw_ + 4)
            y = top + ph - v * s
            d = stagger(j * nb + i, len(metrics) * nb, ctx.delay + 150, 900)
            fill = model_colors[i]
            out.append(f'<rect {motion("m-gy", d)} x="{r(x)}" y="{r(y)}" width="{r(bw_)}" height="{r(v * s)}" rx="3" fill="{fill}"/>')
            col = "var(--accentText)" if i in best[j] and len(best[j]) < nb else None
            out.append(f'<g {motion("m-fade", d + 350)}>' + text(x + bw_ / 2, y - 10, vfmt(v, ctx, int(m.get("decimals", dec))), 17, "middle", 750, fill=col) + "</g>")
        out.append(tspans(gx, h - bottom + 18, wrap(m["name"], 17, gw - 10, max_lines=2), 17, anchor="middle", valign="top", weight=600))
    out.append(f'<line x1="{left}" y1="{r(top + ph)}" x2="{r(w)}" y2="{r(top + ph)}" stroke="var(--text)" stroke-width="1.5"/>')
    lx = left
    for i, mo in enumerate(models):
        fill = model_colors[i]
        out.append(f'<rect x="{r(lx)}" y="6" width="14" height="14" rx="3" fill="{fill}"/>')
        out.append(text(lx + 22, 13, plain(mo["name"]), 16, "start", 600, baseline="middle"))
        lx += 22 + text_w(mo["name"], 16, True) + 30
    if unit:
        out.append(text(w, 13, ctx.t(f"Unité : {unit}", f"Unit: {unit}"), 15, "end", fill="var(--muted)", baseline="middle"))
    out.append("</svg>")
    return Rendered("".join(out), [], {"best": [sorted(b) for b in best]})


def _check_compare(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "metrics", path, list, iss)
    need(data, "models", path, list, iss)
    if iss:
        return iss
    nm = len(data["metrics"])
    for j, m in enumerate(data["metrics"]):
        if not isinstance(m, dict) or not m.get("name"):
            iss.append(Issue("error", "missing", "Métrique sans nom", f"{path}.metrics[{j}]"))
            continue
        if m.get("better", "higher") not in ("higher", "lower"):
            iss.append(Issue("error", "value", "better doit valoir higher ou lower", f"{path}.metrics[{j}].better"))
        check_text(m["name"], f"{path}.metrics[{j}].name", iss, 32)
    for i, mo in enumerate(data["models"]):
        p = f"{path}.models[{i}]"
        if not isinstance(mo, dict) or not mo.get("name"):
            iss.append(Issue("error", "missing", "Modèle sans nom", p))
            continue
        check_numbers(mo.get("values"), f"{p}.values", iss)
        if isinstance(mo.get("values"), list) and len(mo["values"]) != nm:
            iss.append(Issue("error", "cardinality", f"{len(mo['values'])} valeurs pour {nm} métriques", f"{p}.values"))
    units = {m.get("unit", "") for m in data["metrics"] if isinstance(m, dict)}
    if len(units) > 1 and data.get("_variant", "grouped") == "grouped":
        iss.append(Issue("error", "scale", f"Unités différentes {sorted(units)} : barres groupées trompeuses", f"{path}.metrics",
                         suggestion='Utiliser "variant": "scorecard".'))
    if len(data["models"]) > 4 or nm > 6:
        iss.append(Issue("warning", "density", "Plus de 4 modèles ou 6 métriques", path))
    return iss


def _compare_check_variant(data, path):
    return _check_compare(data, path)


REGISTRY["compare"].check = _check_compare


# =========================================================================== line
@component(Spec(
    name="line", family="Série temporelle", numeric=True, variants=["line", "area"],
    doc="Séries temporelles avec réalisé/prévision (pointillés), cible horizontale et étiquettes directes. "
        "Les valeurs manquantes (null) créent une coupure visible, jamais une interpolation.",
    limits={"points": 24, "series": 4},
    example={"x": ["T1", "T2", "T3", "T4"], "series": [{"name": "CA réalisé", "values": [2.0, 2.4, 2.3, 2.8]}],
             "unit": "M€", "decimals": 1, "target": {"value": 2.5, "label": "Objectif trimestriel moyen"}}))
def line(data: dict, ctx: Ctx) -> Rendered:
    xs, series = data["x"], data["series"]
    unit, dec = data.get("unit", ""), int(data.get("decimals", 0))
    w, h = ctx.w, ctx.h
    allv = [v for s in series for v in s["values"] if finite(v)]
    tgt = data.get("target") if isinstance(data.get("target"), dict) else None
    if tgt and finite(tgt.get("value")):
        allv.append(tgt["value"])
    lo = min(0.0, min(allv)) if data.get("zero", True) else min(allv)
    if finite(data.get("yMin")):
        lo = min(lo, data["yMin"]) if data.get("zero", True) else data["yMin"]
    ticks = nice_ticks(lo, max(allv), 4)
    td = max(tick_decimals(ticks), 0)
    left = max(text_w(vfmt(t, ctx, td), 15) for t in ticks) + 14
    right = max(text_w(s.get("name", ""), 17, True) for s in series) + 28 if data.get("endLabels", True) else 20
    right = min(right, w * 0.28)
    top, bottom = 34, 46
    pw, ph = w - left - right, h - top - bottom
    y = lambda v: top + ph - (v - ticks[0]) / (ticks[-1] - ticks[0]) * ph
    n = len(xs)
    x = lambda i: left + (pw * (i / (n - 1)) if n > 1 else pw / 2)
    out = [svg_open(ctx, w, h, plain(data.get("title") or "") + " " + "; ".join(
        f"{plain(s.get('name', ''))}: " + ", ".join(f"{plain(xs[i])} {vfmt(v, ctx, dec, unit)}" for i, v in enumerate(s['values']) if finite(v))
        for s in series))]
    for t in ticks:
        out.append(f'<line x1="{r(left)}" y1="{r(y(t))}" x2="{r(left + pw)}" y2="{r(y(t))}" stroke="var(--line)" stroke-width="1"/>')
        out.append(text(left - 12, y(t), vfmt(t, ctx, td), 16, "end", fill="var(--muted)", baseline="middle"))
    step = max(1, round(n / 12))
    for i, lab in enumerate(xs):
        if i % step == 0 or i == n - 1:
            out.append(text(x(i), h - bottom + 26, plain(lab), 16, "middle", fill="var(--muted)"))
    if tgt and finite(tgt.get("value")):
        ty = y(tgt["value"])
        out.append(f'<line x1="{r(left)}" y1="{r(ty)}" x2="{r(left + pw)}" y2="{r(ty)}" stroke="var(--text)" stroke-width="1.5" stroke-dasharray="6 6"/>')
        out.append(text(left + 8, ty - 10, f'{plain(tgt.get("label", ""))} · {vfmt(tgt["value"], ctx, dec, unit)}', 15, "start", 650, fill="var(--muted)"))
    end_labels: list = []
    for si, s in enumerate(series):
        col = s.get("color") and f"var(--{s['color']})" or ("var(--accent)" if si == 0 else series_color(si))
        vals = s["values"]
        fstart = s.get("forecastFrom")
        segs: list[list[int]] = [[]]
        for i, v in enumerate(vals):
            if finite(v):
                segs[-1].append(i)
            elif segs[-1]:
                segs.append([])
        d0 = ctx.delay + 150 + si * 200
        for seg in segs:
            if len(seg) < 1:
                continue
            if isinstance(fstart, int) and fstart in seg and seg[0] < fstart:
                parts = [(seg[: seg.index(fstart) + 1], False), (seg[seg.index(fstart):], True)]
            else:
                parts = [(seg, isinstance(fstart, int) and seg[0] >= fstart or s.get("kind") == "forecast")]
            for idx, dashed in parts:
                if len(idx) < 2:
                    continue
                pts = " ".join(f"{'M' if k == 0 else 'L'}{r(x(i))},{r(y(vals[i]))}" for k, i in enumerate(idx))
                if ctx.variant == "area" and not dashed and si == 0:
                    area = pts + f" L{r(x(idx[-1]))},{r(y(max(ticks[0], 0)))} L{r(x(idx[0]))},{r(y(max(ticks[0], 0)))} Z"
                    out.append(f'<path {motion("m-fade", d0 + 400)} d="{area}" fill="{col}" fill-opacity=".10"/>')
                dash = ' stroke-dasharray="2 9" stroke-linecap="round"' if dashed else ' stroke-linecap="round"'
                if dashed:
                    out.append(f'<path {motion("m-fade", d0 + 500)} d="{pts}" fill="none" stroke="{col}" stroke-width="4"{dash} stroke-linejoin="round"/>')
                else:
                    out.append(f'<path {motion("m-draw", d0)} pathLength="1" d="{pts}" fill="none" stroke="{col}" stroke-width="4" stroke-linejoin="round"/>')
        lab_mode = data.get("labels", "all" if n <= 8 and len(series) <= 2 else "last")
        for i, v in enumerate(vals):
            if not finite(v):
                continue
            dd = stagger(i, n, d0 + 200, 800)
            out.append(f'<circle {motion("m-pop", dd)} cx="{r(x(i))}" cy="{r(y(v))}" r="6.5" fill="var(--surface)" stroke="{col}" stroke-width="3.5"/>')
            if lab_mode == "all":
                above = si == 0
                lbl = vfmt(v, ctx, dec, unit)
                half = text_w(lbl, 18, True) / 2
                anc, lx = ("start", x(i) - 8) if x(i) - half < 0 else (("end", x(i) + 8) if x(i) + half > w else ("middle", x(i)))
                out.append(f'<g {motion("m-fade", dd + 250)}>' + text(lx, y(v) + (-18 if above else 32), lbl, 18, anc, 750,
                                                                        fill="var(--accentText)" if si == 0 else None) + "</g>")
        if data.get("endLabels", True) and s.get("name"):
            last = max(k for k, vv in enumerate(vals) if finite(vv))
            lines = wrap(s["name"], 17, right - 22, True, 2)
            if lab_mode != "all":
                lines.append(vfmt(vals[last], ctx, dec, unit))
            end_labels.append([y(vals[last]), x(last) + 18, lines, col if si else "var(--accentText)", d0 + 900])
    # de-overlap end labels vertically (keep order, 6px gap)
    end_labels.sort(key=lambda e: e[0])
    for k in range(1, len(end_labels)):
        prev, cur = end_labels[k - 1], end_labels[k]
        need = (len(prev[2]) + len(cur[2])) * 17 * 1.2 / 2 + 6
        if cur[0] - prev[0] < need:
            cur[0] = prev[0] + need
    for yy, xx, lines, col, dd in end_labels:
        y0 = yy - (len(lines) - 1) * 10.2
        out.append(f'<g {motion("m-fade", dd)}>' + "".join(
            text(xx, y0 + j * 20.4, ln, 17, "start", 800 if (j == len(lines) - 1 and lab_mode != "all") else 700, fill=col, baseline="middle")
            for j, ln in enumerate(lines)) + "</g>")
    if lo > 0:
        out.append(text(left, 12, ctx.t("Axe non nul", "Non-zero axis"), 14, "start", 700, fill="var(--negativeText)"))
    out.append("</svg>")
    return Rendered("".join(out), [], {"ticks": ticks})


def _check_line(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "x", path, list, iss)
    need(data, "series", path, list, iss)
    if iss:
        return iss
    for i, s in enumerate(data["series"]):
        p = f"{path}.series[{i}]"
        check_numbers(s.get("values"), f"{p}.values", iss, allow_none=True)
        if isinstance(s.get("values"), list) and len(s["values"]) != len(data["x"]):
            iss.append(Issue("error", "cardinality", f"{len(s['values'])} valeurs pour {len(data['x'])} abscisses", f"{p}.values"))
        if isinstance(s.get("values"), list) and None in s["values"]:
            iss.append(Issue("info", "gap", "Valeurs manquantes : coupure affichée, aucune interpolation", f"{p}.values"))
    if len(data["series"]) > 4:
        iss.append(Issue("warning", "density", "Plus de 4 séries : préférer des petits multiples", path))
    return iss


REGISTRY["line"].check = _check_line


# =========================================================================== waterfall
@component(Spec(
    name="waterfall", family="Pont / waterfall", numeric=True, variants=["vertical"],
    doc="Pont de variance : valeur de départ, variations signées, total calculé (vérifié si fourni).",
    example={"start": {"label": "Objectif", "value": 10.0}, "steps": [{"label": "Écart T1", "value": -0.5}, {"label": "Écart T2", "value": -0.1}],
             "end": {"label": "Projection"}, "unit": "M€", "decimals": 1}))
def waterfall(data: dict, ctx: Ctx) -> Rendered:
    unit, dec = data.get("unit", ""), int(data.get("decimals", 0))
    start, steps = data["start"], data["steps"]
    end_v = start["value"] + sum(s["value"] for s in steps)
    cols = [(start["label"], 0, start["value"], "total")]
    acc = start["value"]
    for s in steps:
        cols.append((s["label"], acc, acc + s["value"], "delta"))
        acc += s["value"]
    cols.append((data.get("end", {}).get("label", "Total"), 0, end_v, "end"))
    w, h = ctx.w, ctx.h
    top, bottom = 44, 62
    ph = h - top - bottom
    lo = min(0.0, min(min(a, b) for _, a, b, _ in cols))
    hi_ = max(max(a, b) for _, a, b, _ in cols)
    ticks = nice_ticks(lo, hi_, 4)
    y = lambda v: top + ph - (v - ticks[0]) / (ticks[-1] - ticks[0]) * ph
    slot = w / len(cols)
    bw_ = min(100, slot * 0.6)
    out = [svg_open(ctx, w, h, "waterfall " + "; ".join(f"{plain(c[0])} {vfmt(c[2] - c[1] if c[3] == 'delta' else c[2], ctx, dec, unit)}" for c in cols))]
    for i, (lab, a, b, kind) in enumerate(cols):
        cx = (i + 0.5) * slot
        y1, y2 = y(max(a, b)), y(min(a, b))
        if kind == "delta":
            fill = "var(--positive)" if b >= a else "var(--negative)"
            val = vfmt(b - a, ctx, dec, unit, signed=True)
        else:
            fill = "var(--accent)" if kind == "end" else "var(--s2)"
            val = vfmt(b, ctx, dec, unit)
        d = stagger(i, len(cols), ctx.delay + 150, 1000)
        out.append(f'<rect {motion("m-gy" if b >= a else "m-gyr", d)} x="{r(cx - bw_ / 2)}" y="{r(y1)}" width="{r(bw_)}" height="{r(max(2, y2 - y1))}" rx="3" fill="{fill}"/>')
        out.append(f'<g {motion("m-fade", d + 300)}>' + text(cx, y1 - 12, val, 19, "middle", 750) + "</g>")
        out.append(tspans(cx, h - bottom + 18, wrap(lab, 16, slot - 8, max_lines=2), 16, anchor="middle", valign="top", fill="var(--muted)"))
        if i < len(cols) - 1:
            nxt = cols[i + 1]
            level = b
            out.append(f'<line x1="{r(cx + bw_ / 2)}" y1="{r(y(level))}" x2="{r(cx + slot - bw_ / 2)}" y2="{r(y(level))}" stroke="var(--muted)" stroke-dasharray="3 4"/>')
    out.append(f'<line x1="0" y1="{r(y(0))}" x2="{r(w)}" y2="{r(y(0))}" stroke="var(--text)" stroke-width="1.5"/>')
    out.append("</svg>")
    return Rendered("".join(out), [], {"end": end_v})


def _check_waterfall(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "start", path, dict, iss)
    need(data, "steps", path, list, iss)
    if iss:
        return iss
    if not finite(data["start"].get("value")):
        iss.append(Issue("error", "value", "start.value doit être un nombre fini", f"{path}.start.value"))
    for i, s in enumerate(data["steps"]):
        if not finite(s.get("value")):
            iss.append(Issue("error", "value", "Variation non numérique", f"{path}.steps[{i}].value"))
    end = data.get("end") or {}
    if finite(end.get("value")) and not iss:
        calc = data["start"]["value"] + sum(s["value"] for s in data["steps"])
        if abs(calc - end["value"]) > 1e-6 * max(1, abs(calc)):
            iss.append(Issue("error", "arithmetic", f"Total incohérent : départ + variations = {calc:g} ≠ {end['value']:g}", f"{path}.end.value"))
    return iss


REGISTRY["waterfall"].check = _check_waterfall


# =========================================================================== funnel
@component(Spec(
    name="funnel", family="Entonnoir / chaîne d'impact", numeric=True, variants=["bars", "steps"],
    doc="Étapes successives avec taux de passage calculés. `steps` = bandeau de grands nombres reliés par des flèches "
        "(idéal pour une chaîne d'impact illustrative, `approx` ajoute ≈).",
    example={"stages": [{"label": "Membres scorés", "value": 4000}, {"label": "Signalés à risque", "value": 1050, "approx": True},
                        {"label": "Vrais départs détectés", "value": 909}], "unit": ""}))
def funnel(data: dict, ctx: Ctx) -> Rendered:
    st = data["stages"]
    unit, dec = data.get("unit", ""), int(data.get("decimals", 0))
    if ctx.variant == "steps":
        items = []
        for i, s in enumerate(st):
            d = stagger(i, len(st), ctx.delay + 100, 900)
            tone = s.get("tone")
            cls = {"accent": " acc", "positive": " pos", "negative": " neg"}.get(tone, "")
            pre = "≈" if s.get("approx") else ""
            val = f'<div class="v{cls}" style="font-size:{60 if len(st) > 3 else 72}px">{esc(pre)}{_counter_html(s, ctx, d)}</div>'
            arrow = '<div class="arr" aria-hidden="true">→</div>' if i < len(st) - 1 else ""
            items.append(f'<div class="kpi" {motion("m-rev", d)} style="border-left:0;padding-left:0">{val}<div class="l">{inline(s["label"])}</div></div>{arrow}')
        cols = " auto ".join(["minmax(0,1fr)"] * len(st))
        html = (f'<div class="funnel-steps" style="display:grid;grid-template-columns:{cols};align-items:center;gap:18px;height:100%">'
                + "".join(items).replace('<div class="arr"', '<div class="arr" style="font-size:34px;color:var(--muted)"') + "</div>")
        return Rendered(html, [], {})
    w, h = ctx.w, ctx.h
    n = len(st)
    rh = h / n
    vmax = max(s["value"] for s in st)
    lw = min(max(text_w(s["label"], 18) for s in st) + 24, w * 0.32)
    rw = max(150, text_w("100 % " + ctx.t("de l’étape préc.", "of previous"), 14) + 24)
    pw = w - lw - rw
    out = [svg_open(ctx, w, h, "funnel " + "; ".join(f"{plain(s['label'])} {vfmt(s['value'], ctx, dec, unit)}" for s in st))]
    for i, s in enumerate(st):
        cy = (i + 0.5) * rh
        bw_ = max(2, pw * s["value"] / vmax)
        x = lw + (pw - bw_) / 2
        d = stagger(i, n, ctx.delay + 150, 900)
        fill = "var(--accent)" if i == n - 1 else "var(--s2)"
        out.append(tspans(0, cy, wrap(s["label"], 18, lw - 20, max_lines=2), 18, weight=600))
        out.append(f'<rect {motion("m-gxc", d)} x="{r(x)}" y="{r(cy - rh * 0.32)}" width="{r(bw_)}" height="{r(rh * 0.64)}" rx="6" fill="{fill}"/>')
        out.append(text(w - rw + 16, cy - 6, ("≈" if s.get("approx") else "") + vfmt(s["value"], ctx, dec, unit), 22, "start", 800, baseline="middle"))
        if i:
            conv = 100 * s["value"] / st[i - 1]["value"] if st[i - 1]["value"] else 0
            out.append(text(w - rw + 16, cy + 20, f"{vfmt(conv, ctx, 0, '%')} {ctx.t('de l’étape préc.', 'of previous')}", 14, "start", fill="var(--muted)", baseline="middle"))
    out.append("</svg>")
    return Rendered("".join(out), [], {})


def _counter_html(s: dict, ctx: Ctx, d: int) -> str:
    from .base import big_value
    return big_value({"value": s["value"], "decimals": s.get("decimals", 0), "unit": s.get("unit", ""), "prefix": s.get("prefix", "")}, ctx, d)


def _check_funnel(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "stages", path, list, iss)
    if iss:
        return iss
    vals = []
    for i, s in enumerate(data["stages"]):
        if not finite(s.get("value")):
            iss.append(Issue("error", "value", "Valeur d'étape non numérique", f"{path}.stages[{i}].value"))
        else:
            vals.append(s["value"])
        check_text(s.get("label"), f"{path}.stages[{i}].label", iss, 48, required=True)
    if len(data["stages"]) > 6:
        iss.append(Issue("error", "density", "Plus de 6 étapes", f"{path}.stages"))
    if any(b > a for a, b in zip(vals, vals[1:])):
        iss.append(Issue("warning", "logic", "Les étapes ne sont pas décroissantes : vérifier qu'il s'agit bien d'un entonnoir", f"{path}.stages"))
    return iss


REGISTRY["funnel"].check = _check_funnel
