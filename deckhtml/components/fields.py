"""Declared data fields of every component: used to reject wrong types, warn on unknown (ignored) fields,
and to document the exact contract in SKILL.md and docs/COMPONENTS.md.

Format: field -> (type, description). Types: str, num, int, bool, list, dict, any. A `*` marks required fields.
Nested item fields are documented in the description.
"""
from __future__ import annotations

VALUE = "value (num), decimals (int), unit (str), prefix (str), signed (bool), approx (bool) or display (str)"

FIELDS: dict[str, dict[str, tuple[str, str]]] = {
    "bars": {"labels*": ("list", "category labels (str)"), "values*": ("list", "numbers, same length as labels"),
             "unit": ("str", "unit after values, e.g. '%', 'M€'"), "prefix": ("str", "before values, e.g. '€'"),
             "decimals": ("int", "0–4"), "highlight": ("any", "index, list of indexes, 'max' or 'min'"),
             "max": ("num", "scale maximum (≥ largest value)"), "track": ("bool", "grey track = full scale (shows its scale)"),
             "target": ("dict", "{value, label} reference line"), "signed": ("bool", "show + on positives"),
             "colorBySign": ("any", "'accent' (+ accent, − ink) or 'semantic' (+ green, − red)"), "color": ("str", "palette token for all bars"),
             "title": ("str", "accessible title")},
    "compare": {"metrics*": ("list", "{name*, unit, better: 'higher'|'lower', decimals}"),
                "models*": ("list", "{name*, values* (one per metric), selected (bool)}"), "decimals": ("int", "default decimals"),
                "title": ("str", "accessible title")},
    "line": {"x*": ("list", "x labels (periods)"), "series*": ("list", "{name, values* (null = gap), kind: 'forecast', forecastFrom (index), color}"),
             "unit": ("str", ""), "decimals": ("int", ""), "target": ("dict", "{value, label} horizontal line"),
             "labels": ("str", "'all' | 'last' | 'none' value labels"), "endLabels": ("bool", "series names at line ends"),
             "zero": ("bool", "axis starts at 0 (default true)"), "yMin": ("num", "axis minimum when zero=false (flagged on the chart)"),
             "title": ("str", "accessible title")},
    "waterfall": {"start*": ("dict", "{label, value}"), "steps*": ("list", "{label, value (signed delta)}"),
                  "end": ("dict", "{label, value (optional, must equal the computed total)}"), "unit": ("str", ""), "decimals": ("int", "")},
    "funnel": {"stages*": ("list", "{label*, value*, approx (bool), tone: accent|positive|negative, unit, decimals}"),
               "unit": ("str", ""), "decimals": ("int", "")},
    "waffle": {"total*": ("int", "population size"), "categories*": ("list", "{label*, value*, color: accent|positive|negative|text|muted}"),
               "dots": ("int", "4–400 dots (default 200)"), "restLabel": ("str", "label of the remainder when categories < total"),
               "unitLabel": ("str", "what one dot represents, e.g. 'students'"), "headline": ("dict", "{" + VALUE + ", label, tone, size}"),
               "arrangement": ("str", "'scatter' | 'ordered'"), "cols": ("int", "columns"), "legendCounts": ("bool", ""), "seed": ("int", "scatter seed")},
    "confusion": {"tn": ("int", "true negatives"), "fp": ("int", "false positives"), "fn": ("int", "false negatives"), "tp": ("int", "true positives"),
                  "labels": ("list", "[negative class, positive class]"), "orientation": ("str", "'rows-predicted' (default) | 'rows-actual'"),
                  "cellLabels": ("dict", "{tn, fp, fn, tp} custom cell captions"), "metrics": ("list", "accuracy, precision, recall, specificity, f1"),
                  "matrices": ("list", "side-by-side: {name, selected, tn, fp, fn, tp}"), "total": ("int", "checked against the sum")},
    "crossval": {"k*": ("int", "2–20 folds"), "stratified": ("bool", ""), "notes": ("list", "≤ 4 short notes")},
    "flow": {"nodes*": ("list", "{id*, label*, sub, kind: actor|system|core|external|store|task|decision|start|end, col, row (grid 0–12), group, emphasis, badge}"),
             "edges": ("list", "{from*, to*, label, style: 'dashed'|'accent', emphasis, bidirectional}"),
             "groups": ("list", "{id*, label*, kind: 'boundary'|'solid'} — lanes in the swimlane variant"), "title": ("str", "accessible title")},
    "erd": {"entities*": ("list", "{name*, fields: [{name*, key: 'pk'|'fk'|'pk,fk'|'uq', type}], col, row, emphasis}"),
            "relations": ("list", "{from*: 'Entity.field', to*: 'Entity.field', cardinality: e.g. 'N:1', '0..N:1'}"), "cols": ("int", "grid columns")},
    "timeline": {"events*": ("list", "{date*, title*, text, emphasis}"), "proportional": ("bool", "space years by time (default true)")},
    "matrix2x2": {"x*": ("dict", "{label*, low, high}"), "y*": ("dict", "{label*, low, high}"),
                  "quadrants": ("list", "4 × {title, text} in order tl, tr, bl, br"), "items": ("list", "{label*, quadrant: tl|tr|bl|br, x, y (0–1 if measured), emphasis}"),
                  "highlight": ("str", "quadrant to tint"), "measured": ("bool", "items placed by x/y data")},
    "concept": {"items*": ("list", "{title*, text, emphasis}"), "center": ("str", "central notion (hub, cycle)"),
                "pyramid": ("bool", "layers variant narrows upward"), "darkTop": ("bool", "layers variant: first layer dark")},
    "gantt": {"tasks*": ("list", "{label*, start* (int), end (int > start), group, emphasis, milestone (bool)}"),
              "periods": ("int", "number of periods"), "unit": ("str", "period prefix, e.g. 'W', 'M', 'S'")},
    "stepper": {"steps*": ("list", "step labels"), "highlight": ("list", "indexes to emphasise")},
    "kpis": {"items*": ("list", "1–4 × {" + VALUE + ", label*, kind: actual|target|forecast|estimate|illustrative|budget, tone: accent|positive|negative, period, text}"),
             "rule": ("bool", "top rule (default true)")},
    "insight": {"items": ("list", "{" + VALUE + ", label, text, tone}"), "value": ("num", "single-item shorthand"),
                "display": ("str", "single-item shorthand"), "label": ("str", ""), "text": ("str", ""), "unit": ("str", ""),
                "decimals": ("int", ""), "prefix": ("str", ""), "signed": ("bool", ""), "tone": ("str", "")},
    "cards": {"items*": ("list", "≤ 5 × {eyebrow, title, number, text, list: [str], count, value…, sections: [{label, text}], footer: {label, text}, tone: dark|accent}"),
              "columns": ("int", "grid columns")},
    "points": {"items*": ("list", "≤ 6 × {title*, text}"), "numbered": ("bool", "default true"), "start": ("int", "first number")},
    "text": {"lead": ("str", "large first sentence"), "paragraphs": ("list", "short paragraphs"), "bullets": ("list", "≤ 6 bullets")},
    "quote": {"text*": ("str", "exact quotation (slide must cite a source)"), "author*": ("str", ""), "role": ("str", "")},
    "table": {"columns*": ("list", "≤ 6 × {label*, style: strong|muted|mono|num|delta, align: left|right|center, unit, decimals, unitInHeader}"),
              "rows*": ("list", "≤ 9 rows: [cells] or {cells, highlight, total}"), "numbered": ("bool", "number badges in first column"),
              "start": ("int", "first badge number"), "note": ("str", "caption under the table"), "continued": ("bool", "continuation of a split table")},
    "recommendations": {"items*": ("list", "≤ 5 × {action*, why, metric, owner, timing, priority, impact (text only)}"),
                        "accentTop": ("bool", "cards variant accent border (default true)")},
    "device": {"screen*": ("dict", "{title, meta, url (browser), theme: 'dark'|'light', items: [{type: card|field|row|button|chips|meter|big|kpis|text|spacer, …}]}"),
               "caption": ("str", "mock-up caption (default: illustrative mock-up)")},
    "image": {"src*": ("str", "data URI, or 'file:relative/path' with the compiler"), "alt*": ("str", ""), "credit*": ("str", "author / licence")},
    "svg": {"svg*": ("str", "SVG markup with viewBox; palette via var(--accent)…"), "alt*": ("str", "")},
}

DEVICE_ITEMS = ("card {kicker, title, sub, badge} · field {label, value} · row {label, value, tone: positive|accent} · "
                "button {label, tone: positive} · chips {items: [str], active: [indexes]} · meter {label, value 0–100} · "
                "big {value} · kpis {items: [{label, value}]} · text {text} · spacer")

TYPES = {"str": str, "num": (int, float), "int": int, "bool": bool, "list": list, "dict": dict}


def check_fields(component: str, data: dict, path: str):
    """Yield (severity, message, path) for unknown or mistyped top-level fields."""
    spec = FIELDS.get(component)
    if not spec:
        return
    known = {k.rstrip("*"): v for k, v in spec.items()}
    for key, val in data.items():
        if key.startswith("_"):
            continue
        if key not in known:
            yield ("warning", f"Champ inconnu « {key} » ignoré par {component} (champs : {', '.join(sorted(known))})", f"{path}.{key}")
            continue
        typ = known[key][0]
        if typ == "any" or val is None:
            continue
        want = TYPES[typ]
        bad = not isinstance(val, want) or (typ in ("num", "int") and isinstance(val, bool))
        if typ == "int" and isinstance(val, float) and val.is_integer():
            bad = False
        if bad:
            yield ("error", f"« {key} » doit être de type {typ} ({known[key][1] or typ})", f"{path}.{key}")
