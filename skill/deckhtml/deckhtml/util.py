"""Shared helpers: escaping, inline markup, locale-aware numbers, deterministic RNG.

Everything here is pure and deterministic: identical input -> identical output.
"""
from __future__ import annotations

import hashlib
import html
import math
import re
from dataclasses import dataclass, field
from typing import Any, Iterable

NNBSP = " "  # narrow no-break space (French thousands separator / before %)
NBSP = " "


# --------------------------------------------------------------------------- escaping
def esc(value: Any) -> str:
    """Escape any value for HTML text or attribute context."""
    return html.escape("" if value is None else str(value), quote=True)


_STRONG = re.compile(r"\*\*(.+?)\*\*")
_TAG_LIKE = re.compile(r"<\s*[A-Za-z/!?]")


def looks_like_html(text: str) -> bool:
    """True when a string contains something that looks like an HTML tag."""
    return bool(_TAG_LIKE.search(text or ""))


def inline(text: Any) -> str:
    """Escape text, then apply the tiny safe markup DeckHTML supports.

    ``**words**`` -> accent highlight; a literal newline -> ``<br>``.
    Nothing else is interpreted, so user strings can never inject markup.
    """
    if text is None:
        return ""
    out = esc(text)
    out = _STRONG.sub(r'<em class="hl">\1</em>', out)
    return out.replace("\n", "<br>")


def plain(text: Any) -> str:
    """Strip DeckHTML markup and return plain text (for aria-labels, titles)."""
    return _STRONG.sub(r"\1", "" if text is None else str(text)).replace("\n", " ").strip()


def text_len(text: Any) -> int:
    return len(plain(text))


# --------------------------------------------------------------------------- numbers
def _group(int_part: str, sep: str) -> str:
    out = []
    while len(int_part) > 3:
        out.insert(0, int_part[-3:])
        int_part = int_part[:-3]
    out.insert(0, int_part)
    return sep.join(out)


def fmt_number(value: float, decimals: int = 0, locale: str = "fr", grouping: bool = True) -> str:
    """Format like ``Intl.NumberFormat(locale, {min/maxFractionDigits: decimals})``.

    French: narrow no-break space for thousands, comma for decimals.
    English: comma for thousands, dot for decimals. Minus sign is U+2212.
    """
    if value is None or not math.isfinite(value):
        raise ValueError("non-finite number")
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(repr(abs(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    neg = value < 0 and q != 0
    s = f"{q:.{decimals}f}"
    int_part, _, frac = s.partition(".")
    fr = locale.lower().startswith("fr")
    if grouping and len(int_part) >= 4:  # Intl groups 4-digit numbers in fr and en
        int_part = _group(int_part, NNBSP if fr else ",")
    out = int_part + ((("," if fr else ".") + frac) if frac else "")
    return ("−" if neg else "") + out


def fmt_value(value: float, *, decimals: int = 0, prefix: str = "", unit: str = "",
              signed: bool = False, locale: str = "fr") -> str:
    """Number + prefix/unit with typographic spacing rules per locale."""
    body = fmt_number(value, decimals, locale)
    if signed and value > 0 and round(value, decimals) != 0:
        body = "+" + body
    return prefix + body + unit_suffix(unit, locale)


def unit_suffix(unit: str, locale: str = "fr") -> str:
    """Return the unit with the right leading space ('' if none)."""
    if not unit:
        return ""
    fr = locale.lower().startswith("fr")
    tight = {"x", "×", "pp", "k", "K", "M", "Md", "bn", "B"}
    if unit.startswith("%"):
        return (NNBSP if fr else "") + unit
    if unit in tight and not fr:
        return unit
    if unit[0] in "   ":
        return unit
    return NBSP + unit


def nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    """Round axis ticks covering [lo, hi] (always including 0 when in range)."""
    if hi == lo:
        hi = lo + 1
    span = hi - lo
    raw = span / max(1, target)
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + step * 0.5:
        ticks.append(round(v, 10))
        v += step
        if len(ticks) > 30:
            break
    if ticks[-1] < hi:
        ticks.append(round(ticks[-1] + step, 10))
    return ticks


def tick_decimals(ticks: Iterable[float]) -> int:
    d = 0
    for t in ticks:
        s = f"{t:.6f}".rstrip("0").rstrip(".")
        if "." in s:
            d = max(d, len(s.split(".")[1]))
    return min(d, 3)


def largest_remainder(values: list[float], total: int) -> list[int]:
    """Allocate ``total`` integer units proportionally (Hamilton method). Exact sum."""
    s = sum(values)
    if s <= 0:
        return [0] * len(values)
    quotas = [v * total / s for v in values]
    floors = [math.floor(q) for q in quotas]
    rest = total - sum(floors)
    order = sorted(range(len(values)), key=lambda i: (-(quotas[i] - floors[i]), i))
    for i in order[:rest]:
        floors[i] += 1
    return floors


# --------------------------------------------------------------------------- determinism
def seed_from(*parts: Any) -> int:
    h = hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()
    return int(h[:12], 16)


class Rng:
    """Tiny deterministic PRNG (mulberry32) — independent of Python's random module."""

    def __init__(self, seed: int):
        self.state = seed & 0xFFFFFFFF

    def next(self) -> float:
        self.state = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    def shuffle(self, items: list) -> list:
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = int(self.next() * (i + 1))
            items[i], items[j] = items[j], items[i]
        return items


def slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", plain(text).lower()).strip("-")
    return s or "x"


def r(v: float, nd: int = 1) -> str:
    """Compact SVG number."""
    out = f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return "0" if out in ("-0", "") else out


# --------------------------------------------------------------------------- diagnostics
@dataclass
class Issue:
    severity: str  # "error" | "warning" | "info"
    type: str
    message: str
    path: str = "$"
    slideId: str | None = None
    suggestion: str | None = None

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}

    def __str__(self) -> str:
        loc = f"[{self.slideId}] " if self.slideId else ""
        sug = f" -> {self.suggestion}" if self.suggestion else ""
        return f"{self.severity.upper()} {loc}{self.path}: {self.message}{sug}"


@dataclass
class Rendered:
    markup: str
    warnings: list[Issue] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


class SpecError(Exception):
    """Raised when a DeckSpec cannot be compiled; carries structured issues."""

    def __init__(self, issues: list[Issue]):
        self.issues = issues
        super().__init__("\n".join(str(i) for i in issues))


_TAG = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)(\s[^<>]*?)?(/?)>")
_ATTR = re.compile(r'\s(class|style)="([^"]*)"')


def merge_attrs(markup: str) -> str:
    """Merge duplicated class/style attributes inside every start tag.

    Components compose motion attributes (``class``/``style``) with their own; HTML keeps only
    the first duplicate, so this pass makes composition safe and deterministic."""
    def fix(m: re.Match) -> str:
        attrs = m.group(2) or ""
        found = _ATTR.findall(attrs)
        if len(found) < 2 or (len({k for k, _ in found}) == len(found)):
            return m.group(0)
        classes, styles = [], []
        for k, v in found:
            (classes if k == "class" else styles).append(v.strip())
        rest = _ATTR.sub("", attrs)
        new = ""
        if classes:
            new += ' class="' + " ".join(c for c in classes if c) + '"'
        if styles:
            new += ' style="' + ";".join(s.rstrip(";") for s in styles if s) + '"'
        return f"<{m.group(1)}{new}{rest}{m.group(3)}>"
    return _TAG.sub(fix, markup)
