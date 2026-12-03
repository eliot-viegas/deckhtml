"""Component framework: registry, render context, validation helpers, SVG/motion helpers.

A component is a pure function ``render(data, ctx) -> Rendered`` plus a ``check(data, path)``
validator and a declarative ``Spec`` (variants, limits, example). Geometry is always computed
from the data and the bounds the layout grants — never from pixel positions chosen by an LLM.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from ..util import Issue, Rendered, esc, fmt_number, fmt_value, inline, looks_like_html, plain, r

REGISTRY: dict[str, "Component"] = {}


@dataclass
class Spec:
    name: str
    family: str
    doc: str
    variants: list[str]
    example: dict
    numeric: bool = False          # carries data -> requires source or explicit dataStatus
    limits: dict = field(default_factory=dict)
    p0: bool = False


@dataclass
class Component:
    spec: Spec
    render: Callable[[dict, "Ctx"], Rendered]
    check: Callable[[dict, str], list[Issue]]


def component(spec: Spec):
    def deco(fn):
        chk = getattr(fn, "check", None) or (lambda d, p: [])
        REGISTRY[spec.name] = Component(spec, fn, chk)
        return fn
    return deco


def checker(name: str):
    """Attach a validator to an already-registered component."""
    def deco(fn):
        REGISTRY[name].check = fn
        return fn
    return deco


@dataclass
class Ctx:
    slide_id: str
    w: float
    h: float
    variant: str
    theme: Any
    lang: str = "fr"
    delay: int = 0          # base animation delay in ms for this block
    block_index: int = 0
    _uid: int = 0

    def uid(self, kind: str) -> str:
        self._uid += 1
        return f"{self.slide_id}-b{self.block_index}-{kind}{self._uid}"

    @property
    def fr(self) -> bool:
        return self.lang.lower().startswith("fr")

    def t(self, fr: str, en: str) -> str:
        return fr if self.fr else en


# --------------------------------------------------------------------------- validation helpers
def need(data: dict, key: str, path: str, kind: type | tuple = (str,), issues: list | None = None) -> list[Issue]:
    issues = [] if issues is None else issues
    if key not in data or data[key] is None or data[key] == "" or data[key] == []:
        issues.append(Issue("error", "missing", f"Champ requis « {key} » manquant", f"{path}.{key}"))
    elif not isinstance(data[key], kind):
        issues.append(Issue("error", "type", f"« {key} » doit être de type {kind}", f"{path}.{key}"))
    return issues


def finite(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def check_numbers(values: Any, path: str, issues: list, allow_none: bool = False, nonneg: bool = False) -> None:
    if not isinstance(values, list) or not values:
        issues.append(Issue("error", "type", "Liste de nombres attendue", path))
        return
    for i, v in enumerate(values):
        if v is None and allow_none:
            continue
        if not finite(v):
            issues.append(Issue("error", "value", f"Valeur non finie ou non numérique : {v!r}", f"{path}[{i}]"))
        elif nonneg and v < 0:
            issues.append(Issue("error", "value", "Valeur négative interdite ici", f"{path}[{i}]"))


def check_len(a: list, b: list, path: str, what: str, issues: list) -> None:
    if isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
        issues.append(Issue("error", "cardinality", f"{what} : {len(a)} libellés pour {len(b)} valeurs", path))


def check_text(v: Any, path: str, issues: list, maxlen: int | None = None, required: bool = False) -> None:
    if v is None or v == "":
        if required:
            issues.append(Issue("error", "missing", "Texte requis", path))
        return
    if not isinstance(v, str):
        issues.append(Issue("error", "type", "Texte attendu", path))
        return
    if looks_like_html(v):
        issues.append(Issue("error", "security", "HTML interdit dans les chaînes (utiliser **gras** ou du texte brut)", path,
                            suggestion="Retirer les balises ; écrire « x < y » avec des espaces."))
    if maxlen and len(plain(v)) > maxlen:
        issues.append(Issue("warning", "density", f"Texte long ({len(plain(v))} > {maxlen} caractères)", path,
                            suggestion="Raccourcir, déplacer dans les notes ou scinder la diapositive."))


# --------------------------------------------------------------------------- formatting
def vfmt(v: float, ctx: Ctx, decimals: int = 0, unit: str = "", prefix: str = "", signed: bool = False) -> str:
    return fmt_value(v, decimals=decimals, unit=unit, prefix=prefix, signed=signed, locale=ctx.lang)


def counter(v: float, ctx: Ctx, decimals: int = 0, signed: bool = False, delay: int = 0, animate: bool = True) -> str:
    """Number span with exact final text; the runtime may count up to it."""
    final = fmt_number(v, decimals, ctx.lang)
    if signed and v > 0 and round(v, decimals) != 0:
        final = "+" + final
    if not animate:
        return f'<span class="num">{esc(final)}</span>'
    sign = ' data-sign="1"' if signed else ""
    return (f'<span class="num" data-to="{r(v, 6)}" data-dec="{decimals}" data-loc="{esc(ctx.lang)}"'
            f'{sign} data-d="{delay}" data-final="{esc(final)}">{esc(final)}</span>')


def big_value(item: dict, ctx: Ctx, delay: int = 0, animate: bool = True) -> str:
    """Render {value, decimals, unit, prefix, signed} or a text value as display markup."""
    if not finite(item.get("value")):
        return f'<span>{inline(item.get("display") or item.get("text") or item.get("value") or "")}</span>'
    unit = item.get("unit", "") or ""
    pre = ("≈" if item.get("approx") else "") + (item.get("prefix", "") or "")
    small_unit = unit and unit.strip() not in ("%", "x", "×", "pts", "pt") and len(unit.strip()) <= 4
    num = counter(item["value"], ctx, int(item.get("decimals", 0)), bool(item.get("signed")), delay, animate)
    from ..util import unit_suffix
    u = unit_suffix(unit, ctx.lang)
    unit_html = (f'<span class="u">{esc(u)}</span>' if small_unit else esc(u)) if unit else ""
    return f'{esc(pre)}{num}{unit_html}'


# --------------------------------------------------------------------------- svg helpers
def svg_open(ctx: Ctx, w: float, h: float, label: str, extra: str = "", natural: bool = False) -> str:
    """Open an SVG whose user units equal canvas pixels at nominal size.

    natural=True keeps the intrinsic aspect (width 100 %, height auto) for visuals whose
    height is computed from the data (waffle, stepper, Gantt, CV matrix)."""
    nat = f' class="nat" width="{r(w)}" height="{r(h)}"' if natural else ""
    # 8px of bleed around the drawing: glyph side-bearings differ between engines (Firefox, WebKit)
    return (f'<svg viewBox="-8 -4 {r(w + 16)} {r(h + 8)}"{nat} preserveAspectRatio="xMidYMid meet" role="img" '
            f'aria-label="{esc(label)}" {extra}>')


def text(x: float, y: float, s: str, size: int = 18, anchor: str = "start", weight: int = 400,
         cls: str = "", fill: str | None = None, extra: str = "", baseline: str | None = None) -> str:
    f = f' fill="{fill}"' if fill else ""
    c = f' class="{cls}"' if cls else ""
    b = f' dominant-baseline="{baseline}"' if baseline else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    return f'<text x="{r(x)}" y="{r(y)}" font-size="{size}" text-anchor="{anchor}"{w}{f}{c}{b} {extra}>{esc(s)}</text>'


def motion(cls: str, delay: int) -> str:
    """class + bounded delay attribute for a motion primitive."""
    delay = max(0, min(1200, int(delay)))
    return f'class="{cls}" style="--d:{delay}ms"'


def stagger(i: int, n: int, base: int = 0, total: int = 700, step_max: int = 150, step_min: int = 40) -> int:
    """Delay for item i of n: 40–150 ms steps, whole sequence within ``total`` ms."""
    if n <= 1:
        return base
    step = max(step_min, min(step_max, total // max(1, n - 1)))
    return min(1200, base + i * step)


def text_w(s: str, size: float, bold: bool = False) -> float:
    """Conservative width estimate for sans-serif text (used for layout budgets)."""
    s = plain(s)
    wide = sum(1 for ch in s if ch in "MWmw@%")
    narrow = sum(1 for ch in s if ch in "iljtf.,:;'|!I ")
    other = len(s) - wide - narrow
    k = 0.6 if bold else 0.56
    return size * (wide * 0.9 + narrow * 0.32 + other * k)


def wrap(s: str, size: float, max_w: float, bold: bool = False, max_lines: int = 3) -> list[str]:
    words = plain(s).split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial, size, bold) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;:") + "…"
    return lines


def tspans(x: float, y: float, lines: list[str], size: int, lh: float = 1.2, anchor: str = "start",
           weight: int = 400, fill: str | None = None, cls: str = "", valign: str = "middle") -> str:
    n = len(lines)
    if valign == "middle":
        y0 = y - (n - 1) * size * lh / 2
    elif valign == "top":
        y0 = y
    else:
        y0 = y - (n - 1) * size * lh
    f = f' fill="{fill}"' if fill else ""
    c = f' class="{cls}"' if cls else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    spans = "".join(f'<tspan x="{r(x)}" y="{r(y0 + i * size * lh)}">{esc(t)}</tspan>' for i, t in enumerate(lines))
    return f'<text font-size="{size}" text-anchor="{anchor}" dominant-baseline="middle"{w}{f}{c}>{spans}</text>'


COLOR_TOKENS = {
    "accent": "var(--accent)", "text": "var(--text)", "ink": "var(--text)", "muted": "var(--soft)",
    "neutral": "var(--soft)", "track": "var(--track)", "positive": "var(--positive)", "negative": "var(--negative)",
    "inverse": "var(--inverse)", "s1": "var(--s1)", "s2": "var(--s2)", "s3": "var(--s3)", "s4": "var(--s4)",
    "s5": "var(--s5)", "s6": "var(--s6)", "line": "var(--line)",
}


def color_token(name: str | None, default: str = "var(--accent)") -> str:
    if not name:
        return default
    return COLOR_TOKENS.get(name, default)


def series_color(i: int) -> str:
    return f"var(--s{(i % 6) + 1})"


def legend(items: list[tuple[str, str]], shape: str = "") -> str:
    if not items:
        return ""
    cls = f' class="{shape}"' if shape else ""
    return '<div class="legend">' + "".join(
        f'<span><i{cls} style="background:{c}"></i>{inline(lbl)}</span>' for lbl, c in items) + "</div>"


def aria_series(labels: list, values: list, unit: str, ctx: Ctx, decimals: int = 0) -> str:
    parts = []
    for l, v in zip(labels, values):
        if finite(v):
            parts.append(f"{plain(l)} {vfmt(v, ctx, decimals, unit)}")
    return "; ".join(parts)
