"""Structural diagrams: architecture/process flow (with orthogonal routing and collision
avoidance), ERD with crow's-foot cardinalities, timeline, 2×2 matrix, concept maps,
Gantt roadmap and stepper."""
from __future__ import annotations

import math
import re
from collections import defaultdict

from ..util import Issue, Rendered, esc, inline, plain, r
from .base import (REGISTRY, Ctx, Spec, check_text, component, finite, motion, need, stagger, svg_open, text,
                   text_w, tspans, wrap)


# --------------------------------------------------------------------------- geometry helpers
def _seg_hits_rect(x1, y1, x2, y2, rect, pad=3) -> bool:
    rx1, ry1, rx2, ry2 = rect[0] + pad, rect[1] + pad, rect[2] - pad, rect[3] - pad
    if x1 == x2:  # vertical
        return rx1 < x1 < rx2 and max(min(y1, y2), ry1) < min(max(y1, y2), ry2)
    if y1 == y2:
        return ry1 < y1 < ry2 and max(min(x1, x2), rx1) < min(max(x1, x2), rx2)
    return False


def _route_hits(pts, rects, skip) -> int:
    hits = 0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        for k, rc in rects.items():
            if k in skip:
                continue
            if _seg_hits_rect(x1, y1, x2, y2, rc):
                hits += 1
    return hits


def _path(pts) -> str:
    return "M" + " L".join(f"{r(x)},{r(y)}" for x, y in pts)


def _markers(uid: str, extra: str = "") -> str:
    return (f'<defs><marker id="{uid}-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="var(--muted)"/></marker>'
            f'<marker id="{uid}-aa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="var(--accent)"/></marker>{extra}</defs>')


def auto_grid(nodes: list[dict], edges: list[dict]) -> dict[str, tuple[int, int]]:
    """Layered layout: column = longest path from a source (back edges ignored), row = order."""
    ids = [n["id"] for n in nodes]
    succ = defaultdict(list)
    for e in edges:
        succ[e["from"]].append(e["to"])
    rank = {i: 0 for i in ids}
    state: dict[str, int] = {}
    order = []

    def dfs(u):
        state[u] = 1
        for v in succ[u]:
            if state.get(v) == 1:
                continue  # back edge
            if v not in state:
                dfs(v)
        state[u] = 2
        order.append(u)
    for i in ids:
        if i not in state:
            dfs(i)
    back = set()
    pos = {u: k for k, u in enumerate(reversed(order))}
    for e in edges:
        if pos.get(e["to"], 0) <= pos.get(e["from"], 0):
            back.add((e["from"], e["to"]))
    for u in reversed(order):
        for v in succ[u]:
            if (u, v) not in back:
                rank[v] = max(rank[v], rank[u] + 1)
    rows: dict[int, int] = defaultdict(int)
    out = {}
    for n in nodes:
        c = n.get("col", rank[n["id"]])
        if isinstance(n.get("row"), int):
            out[n["id"]] = (c, n["row"])
        else:
            out[n["id"]] = (c, rows[c])
            rows[c] += 1
    return out


# =========================================================================== flow
@component(Spec(
    name="flow", family="Architecture et flux", p0=True, variants=["system", "process", "swimlane"],
    doc="Nœuds placés sur une grille logique (col/row facultatifs, sinon disposition en couches), arêtes "
        "orthogonales routées pour éviter les nœuds, ports répartis, groupes/frontières. Types : actor, system, "
        "core, external, store, task, decision, start, end. Un simple organigramme n'est pas du BPMN.",
    limits={"nodes": 16, "edges": 22},
    example={"nodes": [{"id": "u", "label": "Utilisateur", "kind": "actor", "col": 0, "row": 1},
                       {"id": "app", "label": "Application", "sub": "web · mobile", "kind": "core", "col": 1, "row": 1},
                       {"id": "db", "label": "Base de données", "kind": "store", "col": 2, "row": 1}],
             "edges": [{"from": "u", "to": "app", "label": "requête"}, {"from": "app", "to": "db"}]}))
def flow(data: dict, ctx: Ctx) -> Rendered:
    nodes, edges = data["nodes"], data.get("edges", [])
    groups = {g["id"]: g for g in data.get("groups", [])}
    variant = ctx.variant if ctx.variant in ("system", "process", "swimlane") else "system"
    uid = ctx.uid("flow")
    w, h = ctx.w, ctx.h
    grid = auto_grid(nodes, edges)
    lanes = [g for g in data.get("groups", []) if variant == "swimlane"]
    lane_idx = {g["id"]: i for i, g in enumerate(lanes)}
    if variant == "swimlane":
        sub_rows: dict[tuple, int] = {}
        for n in nodes:
            li = lane_idx.get(n.get("group"), 0)
            c = grid[n["id"]][0]
            grid[n["id"]] = (c, li)
    ncols = max(c for c, _ in grid.values()) + 1
    nrows = max(rr for _, rr in grid.values()) + 1
    lane_w = 150 if variant == "swimlane" else 0
    gpad_top = 30 if (groups and variant == "system") else 0
    cw = (w - lane_w) / ncols
    ch = (h - gpad_top) / nrows
    box: dict[str, tuple[float, float, float, float]] = {}
    kinds = {}
    gap_need = 0.0
    for e in edges:
        if e.get("label") and grid[e["from"]][1] == grid[e["to"]][1] and abs(grid[e["from"]][0] - grid[e["to"]][0]) == 1:
            gap_need = max(gap_need, text_w(e["label"], 16) + 30)
    warn: list[Issue] = []
    for n in nodes:
        c, ro = grid[n["id"]]
        cx, cy = lane_w + (c + 0.5) * cw, gpad_top + (ro + 0.5) * ch
        kind = n.get("kind") or ("task" if variant != "system" else "system")
        kinds[n["id"]] = kind
        if kind in ("start", "end"):
            rad = 18
            box[n["id"]] = (cx - rad, cy - rad, cx + rad, cy + rad)
        elif kind == "decision":
            s = min(ch * 0.62, 84, cw * 0.5)
            box[n["id"]] = (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)
        else:
            big = len(nodes) <= 6 and nrows <= 2
            bw = min(cw * (0.86 if variant == "swimlane" else 0.8), (340 if big else 300) if variant == "system" else (280 if big else 230))
            # leave a corridor wide enough for labelled horizontal edges in the same row
            bw = max(min(bw, cw - gap_need), min(150, cw * 0.86))
            bh = min(ch * 0.66, (118 if big else 104) if n.get("sub") else (92 if big else 76))
            if n.get("sub") and text_w(n["sub"], 17) > bw - 24:
                bh = min(ch * 0.8, bh + 20)  # room for a second subtitle line
            if kind == "actor":
                bw = min(bw, 170)
            box[n["id"]] = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
        if box[n["id"]][3] - box[n["id"]][1] < 44 and kind not in ("start", "end", "decision"):
            warn.append(Issue("warning", "density", f"Nœud {n['id']} trop bas ({ch:.0f}px par rangée)", "$",
                              suggestion="Réduire le nombre de rangées ou scinder le diagramme."))
    # equal heights for box-like nodes sharing a row (clean centre line)
    rows_h: dict[int, float] = defaultdict(float)
    for n in nodes:
        if kinds[n["id"]] not in ("start", "end", "decision"):
            b = box[n["id"]]
            rows_h[grid[n["id"]][1]] = max(rows_h[grid[n["id"]][1]], b[3] - b[1])
    for n in nodes:
        if kinds[n["id"]] not in ("start", "end", "decision"):
            x1, y1, x2, y2 = box[n["id"]]
            cy, hh = (y1 + y2) / 2, rows_h[grid[n["id"]][1]]
            box[n["id"]] = (x1, cy - hh / 2, x2, cy + hh / 2)
    out = [svg_open(ctx, w, h, plain(data.get("title") or "diagram") + ": " + "; ".join(
        f"{plain(next((x['label'] for x in nodes if x['id'] == e['from']), e['from']))} → {plain(next((x['label'] for x in nodes if x['id'] == e['to']), e['to']))}"
        + (f" ({plain(e['label'])})" if e.get("label") else "") for e in edges)), _markers(uid)]
    # lanes / groups
    if variant == "swimlane":
        for i, g in enumerate(lanes):
            y0 = gpad_top + i * ch
            fill = "var(--surface2)" if i % 2 == 0 else "none"
            out.append(f'<rect x="0" y="{r(y0)}" width="{r(w)}" height="{r(ch)}" fill="{fill}" stroke="var(--line)"/>')
            out.append(f'<rect x="0" y="{r(y0)}" width="{lane_w - 14}" height="{r(ch)}" fill="var(--inverse)"/>')
            out.append(tspans((lane_w - 14) / 2, y0 + ch / 2, wrap(g["label"], 16, lane_w - 30, True, 3), 16, anchor="middle", weight=700, fill="var(--inverseText)"))
    else:
        for gid, g in groups.items():
            mem = [box[n["id"]] for n in nodes if n.get("group") == gid]
            if not mem:
                continue
            x1, y1 = min(b[0] for b in mem) - 22, min(b[1] for b in mem) - 40
            x2, y2 = max(b[2] for b in mem) + 22, max(b[3] for b in mem) + 18
            x1, y1, x2, y2 = max(x1, 1), max(y1, 1), min(x2, w - 1), min(y2, h - 1)
            dash = ' stroke-dasharray="6 5"' if g.get("kind", "boundary") != "solid" else ""
            out.append(f'<g {motion("m-fade", ctx.delay)}><rect x="{r(x1)}" y="{r(y1)}" width="{r(x2 - x1)}" height="{r(y2 - y1)}" rx="14" fill="none" stroke="var(--muted)"{dash} stroke-width="1.3"/>'
                       + text(x1 + 16, y1 + 22, plain(g["label"]).upper(), 14, "start", 700, fill="var(--muted)", extra='letter-spacing="1.6"') + "</g>")
    # ports
    side_use: dict[tuple, list] = defaultdict(list)
    plans = []
    rects = dict(box)
    for ei, e in enumerate(edges):
        a, b = box[e["from"]], box[e["to"]]
        ca = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2)
        cb = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        (c1, r1), (c2, r2) = grid[e["from"]], grid[e["to"]]
        cands = []
        if r1 == r2 or abs(cb[1] - ca[1]) < 2:
            if c2 > c1:
                cands.append([("R", a), ("L", b), "h"])
            else:
                cands.append([("L", a), ("R", b), "h"])
        elif c1 == c2:
            cands.append([("B", a), ("T", b), "v"] if r2 > r1 else [("T", a), ("B", b), "v"])
        else:
            hs, ht = ("R", "L") if c2 > c1 else ("L", "R")
            vs, vt = ("B", "T") if r2 > r1 else ("T", "B")
            cands += [[(hs, a), (ht, b), "hvh-src"], [(hs, a), (ht, b), "hvh-tgt"], [(vs, a), (vt, b), "vhv"],
                      [(hs, a), (vt, b), "hv"], [(vs, a), (ht, b), "vh"]]
        plans.append((ei, e, cands, ca, cb))
    # choose routes avoiding nodes
    chosen = []
    for ei, e, cands, ca, cb in plans:
        best, best_hits = None, 10 ** 6
        for (s1, a), (s2, b), mode in cands:
            p1 = _port(s1, a, 0)
            p2 = _port(s2, b, 0)
            pts = _orth(p1, p2, mode, grid[e["from"]], grid[e["to"]], cw, ch, lane_w, gpad_top)
            hits = _route_hits(pts, rects, {e["from"], e["to"]})
            if hits < best_hits:
                best, best_hits = ((s1, a), (s2, b), mode), hits
            if hits == 0:
                break
        if best_hits:
            warn.append(Issue("warning", "routing", f"L'arête {e['from']}→{e['to']} traverse un nœud", "$",
                              suggestion="Ajuster col/row des nœuds pour libérer un couloir."))
        chosen.append((ei, e, best))
        side_use[(e["from"], best[0][0])].append(ei)
        side_use[(e["to"], best[1][0])].append(ei)
    for ei, e, ((s1, a), (s2, b), mode) in chosen:
        o1 = _offset(side_use[(e["from"], s1)], ei)
        o2 = _offset(side_use[(e["to"], s2)], ei)
        p1, p2 = _port(s1, a, o1), _port(s2, b, o2)
        pts = _orth(p1, p2, mode, grid[e["from"]], grid[e["to"]], cw, ch, lane_w, gpad_top)
        acc = e.get("emphasis") or e.get("style") == "accent"
        col = "var(--accent)" if acc else "var(--muted)"
        dash = ' stroke-dasharray="7 6"' if e.get("style") == "dashed" else ""
        d = min(1100, ctx.delay + 250 + grid[e["from"]][0] * 160)
        both = ' marker-start="url(#%s-a%s)"' % (uid, "a" if acc else "") if e.get("bidirectional") else ""
        out.append(f'<path {motion("m-draw", d)} pathLength="1" d="{_path(pts)}" fill="none" stroke="{col}" stroke-width="{2.4 if acc else 1.8}"{dash}{both} '
                   f'marker-end="url(#{uid}-a{"a" if acc else ""})"/>')
        if e.get("label"):
            segs = list(zip(pts, pts[1:]))
            (x1, y1), (x2, y2) = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            lab = plain(e["label"])
            tw = text_w(lab, 16) + 14
            seg_len = abs(x1 - x2) + abs(y1 - y2)
            if y1 == y2 and seg_len < tw + 10:
                my -= 17  # short horizontal edge: label sits above the line
                if seg_len < tw - 6:
                    warn.append(Issue("warning", "routing", f"Libellé « {lab} » plus large que le couloir", "$",
                                      suggestion="Raccourcir le libellé ou espacer les colonnes."))
            out.append(f'<g {motion("m-fade", d + 400)}><rect x="{r(mx - tw / 2)}" y="{r(my - 13)}" width="{r(tw)}" height="26" rx="6" fill="var(--bg)"/>'
                       + text(mx, my, lab, 16, "middle", 500, fill="var(--muted)", baseline="middle") + "</g>")
    # nodes on top
    for n in nodes:
        x1, y1, x2, y2 = box[n["id"]]
        kind = kinds[n["id"]]
        bw, bh = x2 - x1, y2 - y1
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        d = min(1000, ctx.delay + 100 + grid[n["id"]][0] * 160)
        g = [f'<g {motion("m-rev", d)}>']
        emph = n.get("emphasis")
        if kind == "start":
            g.append(f'<circle cx="{r(cx)}" cy="{r(cy)}" r="18" fill="var(--surface)" stroke="var(--text)" stroke-width="2"/>')
        elif kind == "end":
            g.append(f'<circle cx="{r(cx)}" cy="{r(cy)}" r="18" fill="var(--surface)" stroke="var(--text)" stroke-width="5"/>')
        elif kind == "decision":
            g.append(f'<path d="M{r(cx)},{r(y1)} L{r(x2)},{r(cy)} L{r(cx)},{r(y2)} L{r(x1)},{r(cy)} Z" fill="var(--accent)"/>')
            g.append(text(cx, cy + 1, "?", 22, "middle", 800, fill="var(--accentOn)", baseline="central"))
        elif kind == "store":
            ry = 9
            g.append(f'<path d="M{r(x1)},{r(y1 + ry)} A{r(bw / 2)},{ry} 0 0 1 {r(x2)},{r(y1 + ry)} V{r(y2 - ry)} A{r(bw / 2)},{ry} 0 0 1 {r(x1)},{r(y2 - ry)} Z" fill="var(--surface)" stroke="var(--text)" stroke-width="1.5"/>')
            g.append(f'<path d="M{r(x1)},{r(y1 + ry)} A{r(bw / 2)},{ry} 0 0 0 {r(x2)},{r(y1 + ry)}" fill="none" stroke="var(--text)" stroke-width="1.5"/>')
        else:
            fill, stroke, dash = "var(--surface)", "var(--line)", ""
            rx = 12
            if kind == "actor":
                fill, stroke, rx = "var(--accent)", "none", bh / 2
            elif kind == "core" or emph:
                fill, stroke = "var(--inverse)", "none"
            elif kind == "external":
                fill, stroke, dash = "var(--surface2)", "var(--muted)", ' stroke-dasharray="5 4"'
            sh = ' filter="drop-shadow(0 4px 10px rgba(0,0,0,.08))"' if kind not in ("external",) and ctx.theme.shadow else ""
            g.append(f'<rect x="{r(x1)}" y="{r(y1)}" width="{r(bw)}" height="{r(bh)}" rx="{r(rx)}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}{sh}/>')
        tc = {"actor": "var(--accentOn)", "core": "var(--inverseText)"}.get(kind, "var(--inverseText)" if emph and kind not in ("decision", "start", "end", "store") else "var(--text)")
        mc = {"actor": "var(--accentOn)", "core": "var(--inverseMuted)"}.get(kind, "var(--inverseMuted)" if emph and kind not in ("decision", "start", "end", "store") else "var(--muted)")
        if kind in ("start", "end", "decision"):
            lab_lines = wrap(n["label"], 17, max(cw * 0.9, 120), True, 2)
            ly = y2 + 14 if kind != "decision" else y2 + 12
            g.append(tspans(cx, ly, lab_lines, 17, anchor="middle", weight=600, valign="top", fill="var(--text)"))
        else:
            fs = (23 if len(nodes) <= 6 and nrows <= 2 else 20) if variant == "system" else (21 if len(nodes) <= 6 and nrows <= 2 else 18)
            lines = wrap(n["label"], fs, bw - 24, True, 2)
            sub = n.get("sub")
            if sub:
                sl = wrap(sub, 17, bw - 24, False, 2 if len(lines) == 1 else 1)
                tot = len(lines) * fs * 1.15 + 6 + 17 * 1.2 * len(sl)
                top = cy - tot / 2 + fs * 0.6
                g.append(tspans(cx, top, lines, fs, 1.15, "middle", 700, tc, valign="top"))
                g.append(tspans(cx, top + len(lines) * fs * 1.15 + 4, sl, 17, 1.2, "middle", 400, mc, valign="top"))
            else:
                g.append(tspans(cx, cy, lines, fs, 1.15, "middle", 700, tc))
        if isinstance(n.get("badge"), (int, str)):
            g.append(f'<circle cx="{r(x1 + 2)}" cy="{r(y1 + 2)}" r="13" fill="var(--inverse)"/>'
                     + text(x1 + 2, y1 + 2, str(n["badge"]), 14, "middle", 700, fill="var(--inverseText)", baseline="central"))
        g.append("</g>")
        out.append("".join(g))
    out.append("</svg>")
    return Rendered("".join(out), warn, {"grid": grid})


def _port(side: str, b, off: float):
    x1, y1, x2, y2 = b
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    return {"R": (x2, cy + off), "L": (x1, cy + off), "T": (cx + off, y1), "B": (cx + off, y2)}[side]


def _offset(users: list, ei: int) -> float:
    n = len(users)
    if n <= 1:
        return 0.0
    k = users.index(ei)
    return (k - (n - 1) / 2) * 14


def _orth(p1, p2, mode, g1, g2, cw, ch, lane_w, top):
    (x1, y1), (x2, y2) = p1, p2
    if mode == "h":
        return [p1, (x2, y1)] if abs(y1 - y2) < 1 else [p1, ((x1 + x2) / 2, y1), ((x1 + x2) / 2, y2), p2]
    if mode == "v":
        return [p1, (x1, y2)] if abs(x1 - x2) < 1 else [p1, (x1, (y1 + y2) / 2), (x2, (y1 + y2) / 2), p2]
    if mode in ("hvh-src", "hvh-tgt"):
        c1, c2 = g1[0], g2[0]
        if mode == "hvh-src":
            gx = lane_w + (c1 + (1 if c2 > c1 else 0)) * cw
        else:
            gx = lane_w + (c2 + (0 if c2 > c1 else 1)) * cw
        return [p1, (gx, y1), (gx, y2), p2]
    if mode == "vhv":
        r1, r2 = g1[1], g2[1]
        gy = top + (r1 + (1 if r2 > r1 else 0)) * ch
        return [p1, (x1, gy), (x2, gy), p2]
    if mode == "hv":
        return [p1, (x2, y1), p2]
    return [p1, (x1, y2), p2]


def _check_flow(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "nodes", path, list, iss)
    if iss:
        return iss
    ids = []
    for i, n in enumerate(data["nodes"]):
        p = f"{path}.nodes[{i}]"
        if not isinstance(n, dict) or not n.get("id"):
            iss.append(Issue("error", "missing", "Nœud sans id", p))
            continue
        ids.append(n["id"])
        check_text(n.get("label"), f"{p}.label", iss, 40, required=True)
        check_text(n.get("sub"), f"{p}.sub", iss, 40)
        for k in ("col", "row"):
            if k in n and (not isinstance(n[k], int) or n[k] < 0 or n[k] > 12):
                iss.append(Issue("error", "value", f"{k} doit être un entier 0–12 (grille logique, pas des pixels)", f"{p}.{k}"))
        if n.get("kind") and n["kind"] not in ("actor", "system", "core", "external", "store", "task", "decision", "start", "end"):
            iss.append(Issue("error", "value", f"kind inconnu {n['kind']!r}", f"{p}.kind"))
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        iss.append(Issue("error", "duplicate", f"IDs de nœuds dupliqués : {sorted(dup)}", f"{path}.nodes"))
    pos = [(n.get("col"), n.get("row")) for n in data["nodes"] if isinstance(n.get("col"), int) and isinstance(n.get("row"), int)]
    if len(pos) != len(set(pos)):
        iss.append(Issue("error", "layout", "Deux nœuds occupent la même cellule col/row", f"{path}.nodes"))
    gids = {g.get("id") for g in data.get("groups", [])}
    for i, n in enumerate(data["nodes"]):
        if n.get("group") and n["group"] not in gids:
            iss.append(Issue("error", "reference", f"Groupe inconnu {n['group']!r}", f"{path}.nodes[{i}].group"))
    for i, e in enumerate(data.get("edges", [])):
        p = f"{path}.edges[{i}]"
        for k in ("from", "to"):
            if e.get(k) not in ids:
                iss.append(Issue("error", "reference", f"Arête orpheline : {k}={e.get(k)!r} inconnu", f"{p}.{k}"))
        if e.get("from") == e.get("to") and e.get("from"):
            iss.append(Issue("error", "reference", "Boucle sur soi-même non représentable", p))
        check_text(e.get("label"), f"{p}.label", iss, 28)
    if len(ids) > 16:
        iss.append(Issue("error", "density", f"{len(ids)} nœuds : scinder le diagramme (vue d'ensemble + zoom)", f"{path}.nodes"))
    return iss


REGISTRY["flow"].check = _check_flow


# =========================================================================== ERD
def _crow(x: float, y: float, card: str, direction: int) -> str:
    """Crow's foot notation at an entity edge. direction=+1 when the line leaves to the right."""
    k = direction
    parts = []
    many = card.endswith("N") or card.endswith("*") or card.endswith("M")
    zero = card.startswith("0")
    if many:
        parts.append(f"M{r(x)},{r(y - 8)} L{r(x + 14 * k)},{r(y)} L{r(x)},{r(y + 8)}")
    else:
        parts.append(f"M{r(x + 7 * k)},{r(y - 8)} V{r(y + 8)}")
    if zero:
        return (f'<path d="{" ".join(parts)}" stroke="var(--text)" stroke-width="1.6" fill="none"/>'
                f'<circle cx="{r(x + 22 * k)}" cy="{r(y)}" r="5" fill="var(--surface)" stroke="var(--text)" stroke-width="1.6"/>')
    parts.append(f"M{r(x + 13 * k)},{r(y - 8)} V{r(y + 8)}" if not many else f"M{r(x + 18 * k)},{r(y - 8)} V{r(y + 8)}")
    return f'<path d="{" ".join(parts)}" stroke="var(--text)" stroke-width="1.6" fill="none"/>'


@component(Spec(
    name="erd", family="ERD", p0=True, variants=["overview", "zoom"],
    doc="Entités avec champs PK/FK, relations ancrées sur les champs, notation crow's foot uniquement si la "
        "cardinalité est fournie (sinon trait simple et mention « non précisée »).",
    limits={"entities": 14, "fields": 9},
    example={"entities": [{"name": "Client", "fields": [{"name": "client_id", "key": "pk"}, {"name": "nom"}]},
                          {"name": "Commande", "fields": [{"name": "commande_id", "key": "pk"}, {"name": "client_id", "key": "fk"}, {"name": "date"}]}],
             "relations": [{"from": "Commande.client_id", "to": "Client.client_id", "cardinality": "N:1"}]}))
def erd(data: dict, ctx: Ctx) -> Rendered:
    ents = data["entities"]
    rels = data.get("relations", [])
    n = len(ents)
    zoom = ctx.variant == "zoom"
    w, h = ctx.w, ctx.h - (48 if rels else 0)
    cols = data.get("cols") or (n if n <= 4 else math.ceil(math.sqrt(n * 1.7)))
    rows = math.ceil(n / cols)
    pos = {}
    k = 0
    for e in ents:
        if isinstance(e.get("col"), int) and isinstance(e.get("row"), int):
            pos[e["name"]] = (e["col"], e["row"])
    used = set(pos.values())
    for e in ents:
        if e["name"] not in pos:
            while (k % cols, k // cols) in used:
                k += 1
            pos[e["name"]] = (k % cols, k // cols)
            used.add(pos[e["name"]])
    cols = max(c for c, _ in pos.values()) + 1
    rows = max(rr for _, rr in pos.values()) + 1
    cw, ch = w / cols, h / rows
    fs = 18 if zoom else (16 if n > 6 else 17)
    rowh = fs * 1.55
    hh = fs * 2.1
    maxf = 9 if zoom else 7
    bw = min(cw * 0.78, 330 if zoom else 250)
    boxes, field_y = {}, {}
    out = [svg_open(ctx, w, h, "ERD: " + ", ".join(plain(e["name"]) for e in ents))]
    warn: list[Issue] = []
    for e in ents:
        c, ro = pos[e["name"]]
        fields = e.get("fields", [])
        shown = fields[:maxf]
        bh = hh + rowh * (len(shown) + (1 if len(fields) > maxf else 0)) + 8
        if bh > ch - 12:
            warn.append(Issue("warning", "density", f"Entité {e['name']} trop haute pour sa cellule", "$",
                              suggestion="Variante overview avec moins de champs ou vue zoom."))
        x = c * cw + (cw - bw) / 2
        y = ro * ch + 16
        boxes[e["name"]] = (x, y, x + bw, y + bh)
        for i, f in enumerate(shown):
            field_y[(e["name"], f["name"])] = y + hh + rowh * (i + 0.5) + 4
    # relations under entities: orthogonal routes that avoid other entities, one corridor per relation
    used_x: dict[int, int] = defaultdict(int)
    for i, rel in enumerate(rels):
        (ea, fa), (eb, fb) = rel["from"].split(".", 1), rel["to"].split(".", 1)
        a, b = boxes[ea], boxes[eb]
        ya = field_y.get((ea, fa), (a[1] + a[3]) / 2)
        yb = field_y.get((eb, fb), (b[1] + b[3]) / 2)
        others = {k: v for k, v in boxes.items() if k not in (ea, eb)}
        cands = []
        for da in (1, -1):
            for db in (1, -1):
                xa = a[2] if da == 1 else a[0]
                xb = b[2] if db == 1 else b[0]
                if da == db:
                    base = max(xa, xb) + 26 if da == 1 else min(xa, xb) - 26
                    mids = [base]
                else:
                    lo, hi_ = sorted((xa, xb))
                    mids = [(lo + hi_) / 2]
                    if da == 1 and xb > xa or da == -1 and xb < xa:
                        mids += [xa + 26 * da, xb - 26 * da]
                for mx in mids:
                    k = used_x[round(mx / 12)]
                    mxo = mx + (k * 9 if k % 2 == 0 else -k * 9)
                    pts = [(xa, ya), (mxo, ya), (mxo, yb), (xb, yb)]
                    # crow's feet must point away from the box
                    ok_dir = (mxo - xa) * da > 0 and (mxo - xb) * db > 0
                    hits = _route_hits(pts, others, set()) + (0 if ok_dir else 5)
                    cands.append((hits, abs(mxo - xa) + abs(mxo - xb) + abs(ya - yb), pts, da, db, mxo))
        # detours through the horizontal corridor above a row of entities
        for gy in [ro_ * ch + 7 for ro_ in range(rows)] + [h - 4]:
            for da in (1, -1):
                for db in (1, -1):
                    xa = a[2] if da == 1 else a[0]
                    xb = b[2] if db == 1 else b[0]
                    k = used_x[round(gy / 12) + 1000]
                    gyo = gy + k * 6
                    pts = [(xa, ya), (xa + 16 * da, ya), (xa + 16 * da, gyo), (xb + 16 * db, gyo), (xb + 16 * db, yb), (xb, yb)]
                    hits = _route_hits(pts, others, set()) + _route_hits(pts[1:-1], {ea: a, eb: b}, set())
                    cands.append((hits, abs(gyo - ya) + abs(gyo - yb) + abs(xa - xb) + 400, pts, da, db, 1000 * 12 + gy))
        hits, _, pts, da, db, mxo = min(cands, key=lambda c: (c[0], c[1]))
        used_x[round(mxo / 12)] += 1
        (xa, ya), (xb, yb) = pts[0], pts[-1]
        if hits:
            warn.append(Issue("warning", "routing", f"Relation {rel['from']} → {rel['to']} traverse une entité", "$",
                              suggestion="Ajuster col/row des entités."))
        d = min(1100, ctx.delay + 500 + i * 90)
        out.append(f'<g {motion("m-fade", d)}><path d="{_path(pts)}" fill="none" stroke="var(--text)" stroke-width="1.4"/>')
        card = rel.get("cardinality")
        if card and ":" in card:
            ca, cb = card.split(":")
            out.append(_crow(xa, ya, ca.strip(), da))
            out.append(_crow(xb, yb, cb.strip(), db))
        out.append("</g>")
    for e in ents:
        x1, y1, x2, y2 = boxes[e["name"]]
        c, ro = pos[e["name"]]
        d = min(1000, ctx.delay + 100 + (ro * cols + c) * 60)
        emph = e.get("emphasis")
        g = [f'<g {motion("m-rev", d)}><rect x="{r(x1)}" y="{r(y1)}" width="{r(x2 - x1)}" height="{r(y2 - y1)}" rx="6" fill="var(--surface)" stroke="var(--text)" stroke-width="1.3"/>',
             f'<path d="M{r(x1)},{r(y1 + hh)} V{r(y1 + 6)} Q{r(x1)},{r(y1)} {r(x1 + 6)},{r(y1)} H{r(x2 - 6)} Q{r(x2)},{r(y1)} {r(x2)},{r(y1 + 6)} V{r(y1 + hh)} Z" fill="{"var(--accent)" if emph else "var(--inverse)"}"/>',
             text((x1 + x2) / 2, y1 + hh / 2, plain(e["name"]), fs + 1, "middle", 700, fill="var(--accentOn)" if emph else "var(--inverseText)", baseline="central")]
        fields = e.get("fields", [])
        for i, f in enumerate(fields[:maxf]):
            fy = y1 + hh + rowh * (i + 0.5) + 4
            key = (f.get("key") or "").lower()
            tag = "PK FK" if key in ("pk,fk", "pkfk", "pk fk") else key.upper()
            if tag:
                g.append(text(x1 + 12, fy, tag, 14, "start", 750, fill="var(--accentText)" if "PK" in tag else "var(--muted)", baseline="central"))
            under = ' text-decoration="underline"' if "pk" in key else ""
            g.append(text(x1 + (62 if tag == "PK FK" else 46), fy, plain(f["name"]), fs, "start", 650 if key else 400,
                          baseline="central", extra=('text-decoration="underline"' if "pk" in key else "")))
            if zoom and f.get("type"):
                g.append(text(x2 - 12, fy, plain(f["type"]), 14, "end", fill="var(--muted)", baseline="central"))
        if len(fields) > maxf:
            g.append(text(x1 + 46, y1 + hh + rowh * (maxf + 0.5) + 4, f"+ {len(fields) - maxf} " + ctx.t("champs", "fields"), 15, "start", fill="var(--muted)", baseline="central"))
        g.append("</g>")
        out.append("".join(g))
    out.append("</svg>")
    has_card = any(rel.get("cardinality") for rel in rels)
    leg = ""
    if rels:
        items = [f'<span><b style="color:var(--accentText)">PK</b> {esc(ctx.t("clé primaire", "primary key"))}</span>',
                 f'<span><b>FK</b> {esc(ctx.t("clé étrangère", "foreign key"))}</span>']
        if has_card:
            items.append(f'<span>{esc(ctx.t("Notation crow’s foot : | un · ⋔ plusieurs · ○ zéro", "Crow’s foot: | one · ⋔ many · ○ zero"))}</span>')
        if any(not rel.get("cardinality") for rel in rels):
            items.append(f'<span>{esc(ctx.t("Trait simple : cardinalité non précisée", "Plain line: cardinality not specified"))}</span>')
        leg = f'<div class="legend">{"".join(items)}</div>'
    return Rendered(f'<div style="display:flex;flex-direction:column;height:100%"><div class="viz" style="flex:1;min-height:0">{"".join(out)}</div>{leg}</div>', warn, {})


def _check_erd(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "entities", path, list, iss)
    if iss:
        return iss
    fields = {}
    names = []
    for i, e in enumerate(data["entities"]):
        p = f"{path}.entities[{i}]"
        if not e.get("name"):
            iss.append(Issue("error", "missing", "Entité sans nom", p))
            continue
        names.append(e["name"])
        fs = [f.get("name") for f in e.get("fields", [])]
        fields[e["name"]] = set(fs)
        if len(fs) != len(set(fs)):
            iss.append(Issue("error", "duplicate", "Champs dupliqués", f"{p}.fields"))
        if not any((f.get("key") or "").lower().startswith("pk") for f in e.get("fields", [])):
            iss.append(Issue("warning", "model", f"Entité {e['name']} sans clé primaire", f"{p}.fields"))
    if len(names) != len(set(names)):
        iss.append(Issue("error", "duplicate", "Entités dupliquées", f"{path}.entities"))
    for i, rel in enumerate(data.get("relations", [])):
        p = f"{path}.relations[{i}]"
        for k in ("from", "to"):
            v = rel.get(k, "")
            if "." not in v:
                iss.append(Issue("error", "reference", "Format attendu Entité.champ", f"{p}.{k}"))
                continue
            en, fn = v.split(".", 1)
            if en not in fields:
                iss.append(Issue("error", "reference", f"Entité inconnue {en!r}", f"{p}.{k}"))
            elif fn not in fields[en]:
                iss.append(Issue("error", "reference", f"Champ inconnu {v!r}", f"{p}.{k}"))
        c = rel.get("cardinality")
        if c and not all(x.strip() in ("1", "0..1", "N", "0..N", "1..N", "M", "*") for x in c.split(":")):
            iss.append(Issue("error", "value", f"Cardinalité invalide {c!r}", f"{p}.cardinality"))
        if not c:
            iss.append(Issue("info", "model", "Cardinalité non fournie : aucune notation inventée", f"{p}.cardinality"))
    if len(names) > 14:
        iss.append(Issue("error", "density", "Plus de 14 entités : vue d'ensemble + zoom", f"{path}.entities"))
    return iss


REGISTRY["erd"].check = _check_erd


# =========================================================================== timeline
@component(Spec(
    name="timeline", family="Frise chronologique", variants=["horizontal", "vertical"],
    doc="Frise qualitative : dates, titres, explications ; un événement peut être mis en avant. "
        "Idéal pour histoire, droit, éthique, roadmap sans chiffres.",
    limits={"events": 7},
    example={"events": [{"date": "1978", "title": "Loi Informatique et Libertés", "text": "Création de la CNIL"},
                        {"date": "2018", "title": "RGPD", "text": "Application dans l'UE", "emphasis": True}]}))
def timeline(data: dict, ctx: Ctx) -> Rendered:
    ev = data["events"]
    n = len(ev)
    if ctx.variant == "vertical":
        items = []
        # scale the type to the room per event so a short chronology fills its column instead of floating
        room = ctx.h / max(n, 1)
        ds, ts, xs_, dc = (32, 32, 23, 190) if room >= 150 else (28, 28, 21, 175) if room >= 120 else (24, 25, 19, 160)
        for i, e in enumerate(ev):
            d = stagger(i, n, ctx.delay + 100, 900)
            acc = e.get("emphasis")
            items.append(
                f'<li {motion("m-rev", d)} style="display:grid;grid-template-columns:{dc}px 28px 1fr;gap:18px;align-items:start;padding:12px 0">'
                f'<b style="font-size:{ds}px;line-height:1.2;color:var(--accentText);text-align:right;font-variant-numeric:tabular-nums">{inline(e["date"])}</b>'
                f'<span style="width:18px;height:18px;margin-top:{round(ds * 0.6 - 8)}px;border-radius:50%;background:{"var(--accent)" if acc else "var(--surface)"};border:3px solid var(--accent)"></span>'
                f'<div><h3 style="font-size:{ts}px;line-height:1.2">{inline(e["title"])}</h3>'
                + (f'<p style="font-size:{xs_}px;color:var(--muted);line-height:1.45;margin-top:4px">{inline(e["text"])}</p>' if e.get("text") else "")
                + "</div></li>")
        html = (f'<ol style="position:relative;display:flex;flex-direction:column;justify-content:space-evenly;height:100%">'
                f'<span aria-hidden="true" style="position:absolute;left:{dc + 31}px;top:6%;bottom:6%;width:2px;background:var(--line)"></span>{"".join(items)}</ol>')
        return Rendered(html, [], {})
    w, h = ctx.w, ctx.h
    alt = n > 4
    slot = w / n
    tw = min(slot * (1.8 if alt else 0.92), 360)

    def measure(k: float):
        fd, ft, fx = 20 * k, 21 * k, 17 * k
        bl = []
        for e in ev:
            tl = wrap(e["title"], ft, tw, True, 2)
            xl = wrap(e.get("text", ""), fx, tw, False, 3) if e.get("text") else []
            bl.append((tl, xl, 30 * k + 12 + len(tl) * ft * 1.2 + (len(xl) * fx * 1.35 + 6 if xl else 0)))
        up = max((b[2] for i, b in enumerate(bl) if alt and i % 2 == 0), default=0)
        down = max((b[2] for i, b in enumerate(bl) if not (alt and i % 2 == 0)), default=0)
        return bl, ((up + 44) if alt else 24) + 30 + down + 8
    # a chronology alone in a tall block gets a larger type scale instead of floating in empty space
    for kf in (1.35, 1.2, 1.0):
        blocks, H0 = measure(kf)
        if kf == 1.0 or H0 <= h * 0.85:
            break
    fd, ft, fx = 20 * kf, 21 * kf, 17 * kf
    years = [re.match(r"\D*(\d{4})", str(e["date"])) for e in ev]
    if data.get("proportional", True) and all(years) and n > 2:
        ys = [int(m.group(1)) for m in years]
        span = (ys[-1] - ys[0]) or 1
        margin = min(tw / 2 + 4, w * 0.12)
        xs = [margin + (y - ys[0]) / span * (w - 2 * margin) for y in ys]
        # labels on the same side must not overlap: neighbours (or every other event when alternating)
        step_back, need = (2, tw + 14) if alt else (1, tw + 14)
        for k in range(1, n):
            xs[k] = max(xs[k], xs[k - 1] + 30)
            if k >= step_back:
                xs[k] = max(xs[k], xs[k - step_back] + need)
        if xs[-1] > w - margin + 1:  # cannot be proportional without collisions: even spacing instead
            xs = [(i + 0.5) * slot for i in range(n)]
    else:
        xs = [(i + 0.5) * slot for i in range(n)]
    up_max = max((b[2] for i, b in enumerate(blocks) if alt and i % 2 == 0), default=0)
    down_max = max((b[2] for i, b in enumerate(blocks) if not (alt and i % 2 == 0)), default=0)
    ly = (up_max + 44) if alt else 24
    H = ly + 30 + down_max + 8
    out = [svg_open(ctx, w, H, "; ".join(f"{plain(e['date'])}: {plain(e['title'])}" for e in ev), natural=H > h * 0.98)]
    out.append(f'<path {motion("m-draw", ctx.delay)} pathLength="1" d="M{r(max(0, xs[0] - 30))},{r(ly)} H{r(min(w, xs[-1] + 30))}" stroke="var(--text)" stroke-width="2"/>')
    for i, e in enumerate(ev):
        cx = xs[i]
        d = stagger(i, n, ctx.delay + 200, 1000)
        acc = e.get("emphasis")
        up = alt and i % 2 == 0
        tl, xl, bh = blocks[i]
        g = [f'<g {motion("m-rev", d)}>']
        g.append(f'<circle cx="{r(cx)}" cy="{r(ly)}" r="{11 if acc else 8}" fill="{"var(--accent)" if acc else "var(--surface)"}" stroke="var(--accent)" stroke-width="3"/>')
        ytop = ly - 30 - bh if up else ly + 30
        if up:
            g.append(f'<line x1="{r(cx)}" y1="{r(ly - 13)}" x2="{r(cx)}" y2="{r(ly - 26)}" stroke="var(--line)" stroke-width="2"/>')
        tx = min(max(cx, tw / 2 + 2), w - tw / 2 - 2)  # keep wrapped labels inside the frame
        g.append(text(tx, ytop + 14 * kf, plain(e["date"]), round(fd, 1), "middle", 800, fill="var(--accentText)", baseline="middle"))
        g.append(tspans(tx, ytop + 30 * kf + 12, tl, round(ft, 1), 1.2, "middle", 700, valign="top"))
        if xl:
            g.append(tspans(tx, ytop + 30 * kf + 12 + len(tl) * ft * 1.2 + 6, xl, round(fx, 1), 1.35, "middle", 400, "var(--muted)", valign="top"))
        g.append("</g>")
        out.append("".join(g))
    out.append("</svg>")
    return Rendered("".join(out), [], {})


def _check_timeline(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "events", path, list, iss)
    if iss:
        return iss
    for i, e in enumerate(data["events"]):
        check_text(e.get("date"), f"{path}.events[{i}].date", iss, 18, required=True)
        check_text(e.get("title"), f"{path}.events[{i}].title", iss, 48, required=True)
        check_text(e.get("text"), f"{path}.events[{i}].text", iss, 110)
    if len(data["events"]) > 8:
        iss.append(Issue("error", "density", "Plus de 8 événements", f"{path}.events"))
    return iss


REGISTRY["timeline"].check = _check_timeline


# =========================================================================== matrix 2x2
@component(Spec(
    name="matrix2x2", family="Matrice 2×2", variants=["quadrants"],
    doc="Matrice stratégique : deux axes nommés, quatre quadrants, éléments positionnés par quadrant "
        "(qualitatif, mention affichée) ou par coordonnées 0–1 si `measured: true`.",
    example={"x": {"label": "Effort", "low": "faible", "high": "élevé"}, "y": {"label": "Impact", "low": "faible", "high": "fort"},
             "quadrants": [{"title": "Paris", "text": "Fort impact, effort élevé"}, {"title": "Gains rapides"}, {"title": "À éviter"}, {"title": "Compléments"}],
             "items": [{"label": "Option A", "quadrant": "tr", "emphasis": True}]}))
def matrix2x2(data: dict, ctx: Ctx) -> Rendered:
    w, h = ctx.w, ctx.h - (34 if (data.get("items") and not data.get("measured")) else 0)
    left, bottom = 46, 46
    pw, ph = w - left, h - bottom
    out = [svg_open(ctx, w, h, f"2x2: {plain(data['x']['label'])} × {plain(data['y']['label'])}")]
    qs = data.get("quadrants") or []
    qpos = [("tl", 0, 0), ("tr", 1, 0), ("bl", 0, 1), ("br", 1, 1)]
    hi_q = data.get("highlight")
    for i, (key, qx, qy) in enumerate(qpos):
        x, y = left + qx * pw / 2, qy * ph / 2
        fill = "var(--accentSoft)" if hi_q == key else "var(--surface2)"
        out.append(f'<rect {motion("m-fade", ctx.delay + i * 80)} x="{r(x + 3)}" y="{r(y + 3)}" width="{r(pw / 2 - 6)}" height="{r(ph / 2 - 6)}" rx="10" fill="{fill}"/>')
        if i < len(qs):
            q = qs[i]
            out.append(tspans(x + 26, y + 36, wrap(q.get("title", ""), 22, pw / 2 - 60, True, 2), 22, 1.2, "start", 750,
                              "var(--accentText)" if hi_q == key else None, valign="top"))
            if q.get("text"):
                tl = len(wrap(q.get("title", ""), 22, pw / 2 - 60, True, 2))
                out.append(tspans(x + 26, y + 36 + tl * 26 + 8, wrap(q["text"], 17, pw / 2 - 60, False, 3), 17, 1.35, "start", 400,
                                  "var(--text)" if hi_q == key else "var(--muted)", valign="top"))
    out.append(f'<path d="M{left},0 V{r(ph)} H{r(w)}" fill="none" stroke="var(--text)" stroke-width="2" marker-end="url(#{ctx.slide_id}-m2a)"/>')
    out.append(f'<defs><marker id="{ctx.slide_id}-m2a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--text)"/></marker></defs>')
    xl, yl = data["x"], data["y"]
    out.append(text(left + pw / 2, h - 10, plain(xl["label"]), 18, "middle", 700))
    if xl.get("low"):
        out.append(text(left + 8, h - 10, plain(xl["low"]), 16, "start", fill="var(--muted)"))
    if xl.get("high"):
        out.append(text(w, h - 10, plain(xl["high"]), 16, "end", fill="var(--muted)"))
    out.append(f'<text transform="translate(18 {r(ph / 2)}) rotate(-90)" font-size="18" font-weight="700" text-anchor="middle">{esc(plain(yl["label"]))}</text>')
    if yl.get("high"):
        out.append(f'<text transform="translate(18 8) rotate(-90)" font-size="16" text-anchor="end" fill="var(--muted)">{esc(plain(yl["high"]))}</text>')
    if yl.get("low"):
        out.append(f'<text transform="translate(18 {r(ph - 8)}) rotate(-90)" font-size="16" text-anchor="start" fill="var(--muted)">{esc(plain(yl["low"]))}</text>')
    measured = bool(data.get("measured"))
    per_q: dict[str, int] = defaultdict(int)
    for i, it in enumerate(data.get("items", [])):
        if measured and finite(it.get("x")) and finite(it.get("y")):
            cx, cy = left + it["x"] * pw, ph - it["y"] * ph
        else:
            q = it.get("quadrant", "tr")
            qx, qy = {"tl": (0, 0), "tr": (1, 0), "bl": (0, 1), "br": (1, 1)}[q]
            k = per_q[q]
            per_q[q] += 1
            cx = left + qx * pw / 2 + 40
            cy = qy * ph / 2 + ph / 2 - 40 - k * 38
        acc = it.get("emphasis")
        d = ctx.delay + 400 + i * 100
        lab = plain(it["label"])
        out.append(f'<g {motion("m-pop", d)}><circle cx="{r(cx)}" cy="{r(cy)}" r="{10 if acc else 8}" fill="{"var(--accent)" if acc else "var(--s2)"}"/>'
                   + text(cx + 16, cy, lab, 18, "start", 700 if acc else 500, baseline="middle") + "</g>")
    out.append("</svg>")
    note = ""
    if not measured and data.get("items"):
        note = f'<p class="caption" style="margin-top:8px">{esc(ctx.t("Positionnement qualitatif, non mesuré", "Qualitative positioning, not measured"))}</p>'
    return Rendered(f'<div style="display:flex;flex-direction:column;height:100%"><div class="viz" style="flex:1;min-height:0">{"".join(out)}</div>{note}</div>', [], {})


def _check_m2(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    for k in ("x", "y"):
        if not isinstance(data.get(k), dict) or not data[k].get("label"):
            iss.append(Issue("error", "missing", f"Axe {k} avec label requis", f"{path}.{k}"))
    for i, it in enumerate(data.get("items", [])):
        if it.get("quadrant") and it["quadrant"] not in ("tl", "tr", "bl", "br"):
            iss.append(Issue("error", "value", "quadrant : tl, tr, bl ou br", f"{path}.items[{i}].quadrant"))
        if data.get("measured"):
            for c in ("x", "y"):
                if not finite(it.get(c)) or not 0 <= it[c] <= 1:
                    iss.append(Issue("error", "value", f"{c} doit être dans [0,1]", f"{path}.items[{i}].{c}"))
    return iss


REGISTRY["matrix2x2"].check = _check_m2


# =========================================================================== concept map
@component(Spec(
    name="concept", family="Schéma conceptuel", variants=["hub", "cycle", "layers"],
    doc="Concepts qualitatifs : `hub` (notion centrale + dimensions), `cycle` (étapes récurrentes), "
        "`layers` (couches/niveaux empilés). Aucun chiffre requis.",
    limits={"items": 8},
    example={"center": "Consentement", "items": [{"title": "Libre", "text": "sans pression"}, {"title": "Éclairé", "text": "information claire"},
                                                  {"title": "Spécifique"}, {"title": "Révocable"}]}))
def concept(data: dict, ctx: Ctx) -> Rendered:
    items = data["items"]
    n = len(items)
    w, h = ctx.w, ctx.h
    if ctx.variant == "layers":
        lh = h / n
        out = [svg_open(ctx, w, h, "; ".join(plain(i["title"]) for i in items))]
        for i, it in enumerate(items):
            inset = (i * w * 0.05) if data.get("pyramid") else 0
            y = i * lh
            d = stagger(i, n, ctx.delay + 100, 900)
            acc = it.get("emphasis")
            fill = "var(--accent)" if acc else ("var(--inverse)" if i == 0 and data.get("darkTop") else "var(--surface)")
            tc = "var(--accentOn)" if acc else ("var(--inverseText)" if fill == "var(--inverse)" else "var(--text)")
            mc = "var(--accentOn)" if acc else ("var(--inverseMuted)" if fill == "var(--inverse)" else "var(--muted)")
            out.append(f'<g {motion("m-rev", d)}><rect x="{r(inset)}" y="{r(y + 4)}" width="{r(w - 2 * inset)}" height="{r(lh - 8)}" rx="10" fill="{fill}" stroke="var(--line)"/>'
                       + text(inset + 28, y + lh / 2, plain(it["title"]), 23, "start", 750, fill=tc, baseline="middle")
                       + (tspans(inset + 28 + max(260, text_w(it["title"], 23, True) + 40), y + lh / 2, wrap(it.get("text", ""), 18, w - 2 * inset - 360, False, 2), 18, 1.3, "start", 400, mc) if it.get("text") else "")
                       + "</g>")
        out.append("</svg>")
        return Rendered("".join(out), [], {})
    cx, cy = w / 2, h / 2
    R = min(w * 0.36, h * 0.38)
    out = [svg_open(ctx, w, h, plain(data.get("center", "")) + ": " + ", ".join(plain(i["title"]) for i in items)),
           f'<defs><marker id="{ctx.slide_id}-cyc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker></defs>']
    angs = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    bw = min(250, w * 0.24)
    if ctx.variant == "cycle":
        for i in range(n):
            a1, a2 = angs[i] + 0.32, angs[(i + 1) % n] - 0.32
            if a2 < a1:
                a2 += 2 * math.pi
            x1, y1 = cx + R * math.cos(a1), cy + R * math.sin(a1)
            x2, y2 = cx + R * math.cos(a2), cy + R * math.sin(a2)
            out.append(f'<path {motion("m-draw", ctx.delay + 300 + i * 120)} pathLength="1" d="M{r(x1)},{r(y1)} A{r(R)},{r(R)} 0 0 1 {r(x2)},{r(y2)}" fill="none" stroke="var(--accent)" stroke-width="2.5" marker-end="url(#{ctx.slide_id}-cyc)"/>')
    else:
        for i, a in enumerate(angs):
            out.append(f'<line {motion("m-fade", ctx.delay + 200)} x1="{r(cx)}" y1="{r(cy)}" x2="{r(cx + R * 0.78 * math.cos(a))}" y2="{r(cy + R * 0.78 * math.sin(a))}" stroke="var(--line)" stroke-width="2"/>')
    if data.get("center"):
        cr = min(110, R * 0.42)
        longest = max((text_w(wd, 1, True) for wd in plain(data["center"]).split()), default=1)
        cfs = max(14, min(22, int(cr * 1.5 / longest)))
        out.append(f'<g {motion("m-pop", ctx.delay)}><circle cx="{r(cx)}" cy="{r(cy)}" r="{r(cr)}" fill="var(--inverse)"/>'
                   + tspans(cx, cy, wrap(data["center"], cfs, cr * 1.5, True, 3), cfs, 1.15, "middle", 750, "var(--inverseText)") + "</g>")
    for i, (it, a) in enumerate(zip(items, angs)):
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        d = stagger(i, n, ctx.delay + 250, 900)
        longest = max((text_w(wd, 1, True) for wd in plain(it["title"]).split()), default=1)
        fs = max(15, min(21, int((bw - 28) / longest)))
        tl = wrap(it["title"], fs, bw - 24, True, 3)
        xl = wrap(it.get("text", ""), 17, bw - 24, False, 2) if it.get("text") else []
        bh = 22 + len(tl) * (fs + 4) + (len(xl) * 22 + 6 if xl else 0)
        acc = it.get("emphasis")
        x0 = min(max(x - bw / 2, 0), w - bw)
        y0 = min(max(y - bh / 2, 0), h - bh)
        out.append(f'<g {motion("m-rev", d)}><rect x="{r(x0)}" y="{r(y0)}" width="{r(bw)}" height="{r(bh)}" rx="12" fill="{"var(--accent)" if acc else "var(--surface)"}" stroke="var(--line)"/>'
                   + tspans(x0 + bw / 2, y0 + 14 + 10, tl, fs, 1.18, "middle", 750, "var(--accentOn)" if acc else None, valign="top")
                   + (tspans(x0 + bw / 2, y0 + 18 + len(tl) * (fs + 4) + 8, xl, 17, 1.3, "middle", 400, "var(--accentOn)" if acc else "var(--muted)", valign="top") if xl else "")
                   + "</g>")
    out.append("</svg>")
    return Rendered("".join(out), [], {})


def _check_concept(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "items", path, list, iss)
    if iss:
        return iss
    for i, it in enumerate(data["items"]):
        check_text(it.get("title"), f"{path}.items[{i}].title", iss, 36, required=True)
        check_text(it.get("text"), f"{path}.items[{i}].text", iss, 80)
    if len(data["items"]) > 8:
        iss.append(Issue("error", "density", "Plus de 8 éléments", f"{path}.items"))
    return iss


REGISTRY["concept"].check = _check_concept


# =========================================================================== gantt
@component(Spec(
    name="gantt", family="Roadmap / Gantt", variants=["bars"],
    doc="Plan de déploiement : tâches avec début/fin en unités entières (semaines, mois), jalons, "
        "regroupement par phase. Aucune date réelle inventée : unités relatives acceptées.",
    limits={"tasks": 10},
    example={"unit": "S", "periods": 12, "tasks": [{"label": "Cadrage", "start": 0, "end": 4, "group": "Phase 1"},
                                                   {"label": "Pilote", "start": 4, "end": 8, "group": "Phase 2"},
                                                   {"label": "Déploiement", "start": 8, "end": 12, "group": "Phase 3", "emphasis": True}]}))
def gantt(data: dict, ctx: Ctx) -> Rendered:
    tasks = data["tasks"]
    P = int(data.get("periods") or max(t.get("end", t["start"] + 1) for t in tasks))
    unit = data.get("unit", "S")
    w, h = ctx.w, ctx.h
    lw = min(max(text_w(t["label"], 19, True) for t in tasks) + 30, w * 0.3)
    top = 44
    rh = min(70, (h - top) / len(tasks))
    pw = w - lw
    cw = pw / P
    out = [svg_open(ctx, w, top + rh * len(tasks), natural=True, label="; ".join(f"{plain(t['label'])}: {unit}{t['start'] + 1}" + (f"–{unit}{t['end']}" if t.get("end") else "") for t in tasks))]
    step = 1 if P <= 16 else 2 if P <= 32 else 4
    for p in range(P):
        x = lw + p * cw
        if p % 2 == 0:
            out.append(f'<rect x="{r(x)}" y="{top - 6}" width="{r(cw)}" height="{r(rh * len(tasks) + 6)}" fill="var(--surface2)"/>')
        if p % step == 0:
            out.append(text(x + cw / 2, 18, f"{unit}{p + 1}", 16, "middle", 600, fill="var(--muted)"))
    groups = []
    for t in tasks:
        if t.get("group") and t["group"] not in groups:
            groups.append(t["group"])
    for i, t in enumerate(tasks):
        y = top + i * rh
        d = stagger(i, len(tasks), ctx.delay + 150, 900)
        out.append(tspans(0, y + rh / 2, wrap(t["label"], 19, lw - 24, True, 2), 19, 1.15, "start", 650))
        gi = groups.index(t["group"]) if t.get("group") in groups else 0
        fill = "var(--accent)" if t.get("emphasis") else "var(--s2)"
        if t.get("milestone"):
            x = lw + t["start"] * cw
            out.append(f'<path {motion("m-pop", d)} d="M{r(x)},{r(y + rh / 2 - 14)} L{r(x + 14)},{r(y + rh / 2)} L{r(x)},{r(y + rh / 2 + 14)} L{r(x - 14)},{r(y + rh / 2)} Z" fill="var(--accent)"/>')
        else:
            x = lw + t["start"] * cw
            bw = (t["end"] - t["start"]) * cw
            out.append(f'<rect {motion("m-gx", d)} x="{r(x + 2)}" y="{r(y + rh * 0.2)}" width="{r(bw - 4)}" height="{r(rh * 0.6)}" rx="8" fill="{fill}"/>')
            if t.get("group") and bw > text_w(t["group"], 17, True) + 24:
                out.append(f'<g {motion("m-fade", d + 400)}>' + text(x + 14, y + rh / 2, plain(t["group"]), 17, "start", 700,
                                                                      fill="var(--accentOn)" if t.get("emphasis") else "var(--inverseText)", baseline="middle") + "</g>")
    out.append("</svg>")
    return Rendered("".join(out), [], {"periods": P})


def _check_gantt(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "tasks", path, list, iss)
    if iss:
        return iss
    P = data.get("periods")
    for i, t in enumerate(data["tasks"]):
        p = f"{path}.tasks[{i}]"
        check_text(t.get("label"), f"{p}.label", iss, 40, required=True)
        s, e = t.get("start"), t.get("end", t.get("start"))
        if not isinstance(s, int) or (not t.get("milestone") and (not isinstance(e, int) or e <= s)) or s < 0:
            iss.append(Issue("error", "value", "start/end entiers avec end > start", p))
        elif isinstance(P, int) and (t.get("end", s) > P):
            iss.append(Issue("error", "value", f"Fin {t.get('end')} au-delà de periods={P}", p))
    if len(data["tasks"]) > 10:
        iss.append(Issue("error", "density", "Plus de 10 tâches", f"{path}.tasks"))
    return iss


REGISTRY["gantt"].check = _check_gantt


# =========================================================================== stepper
@component(Spec(
    name="stepper", family="Parcours / étapes", variants=["line"],
    doc="Rappel d'un parcours en étapes numérotées avec mise en avant de certaines étapes "
        "(ex. étapes concernées par les recommandations).",
    example={"steps": ["Connexion", "Vérification", "Choix", "Paiement", "Confirmation"], "highlight": [1, 3]}))
def stepper(data: dict, ctx: Ctx) -> Rendered:
    steps = data["steps"]
    hi = set(data.get("highlight") or [])
    n = len(steps)
    w = ctx.w
    slot = w / n
    # larger circles and labels when the block has room (a stepper given a whole row should not look like a footnote)
    k = 1.4 if ctx.h >= 190 and slot >= 190 else 1.2 if ctx.h >= 140 and slot >= 160 else 1.0
    cy, fl = 26 * k, round(17 * k, 1)
    h = min(max(ctx.h, 104), 104 * k)
    out = [svg_open(ctx, w, h, "; ".join(f"{i + 1}. {plain(s)}" for i, s in enumerate(steps)), natural=True)]
    out.append(f'<line x1="{r(slot / 2)}" y1="{r(cy)}" x2="{r(w - slot / 2)}" y2="{r(cy)}" stroke="var(--line)" stroke-width="2"/>')
    for i, s in enumerate(steps):
        cx = (i + 0.5) * slot
        on = i in hi
        d = stagger(i, n, ctx.delay + 100, 800)
        out.append(f'<g {motion("m-pop", d)}><circle cx="{r(cx)}" cy="{r(cy)}" r="{r((19 if on else 16) * k)}" fill="{"var(--accent)" if on else "var(--surface)"}" stroke="{"var(--accent)" if on else "var(--line)"}" stroke-width="2"/>'
                   + text(cx, cy, str(i + 1), round(15 * k, 1), "middle", 750, fill="var(--accentOn)" if on else "var(--muted)", baseline="central") + "</g>")
        out.append(tspans(cx, 64 * k, wrap(s, fl, slot - 6, on, 2), fl, 1.15, "middle", 700 if on else 400, None if on else "var(--muted)", valign="top"))
    out.append("</svg>")
    return Rendered("".join(out), [], {})


def _check_stepper(data: dict, path: str) -> list[Issue]:
    iss: list[Issue] = []
    need(data, "steps", path, list, iss)
    if not iss and len(data["steps"]) > 12:
        iss.append(Issue("error", "density", "Plus de 12 étapes", f"{path}.steps"))
    for i in data.get("highlight") or []:
        if not isinstance(i, int) or not 0 <= i < len(data.get("steps", [])):
            iss.append(Issue("error", "reference", f"highlight {i!r} hors limites", f"{path}.highlight"))
    return iss


REGISTRY["stepper"].check = _check_stepper
