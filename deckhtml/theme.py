"""Art-direction system: colour parsing, semantic roles, contrast and style grammars.

Input is whatever the user wrote ("bleu nuit et blanc", "#E10A1E, noir", "olive / crème").
Output is a ``Theme`` with semantic roles (bg, surface, text, muted, accent, accentOn,
accentText, line, positive, negative, dark…) whose text pairs are contrast-checked.
User colours stay recognisable; when a colour cannot carry text accessibly its *role*
changes (decorative fill + darker text variant) instead of shipping unreadable text.
"""
from __future__ import annotations

import colorsys
import re
from dataclasses import dataclass, field

from .util import Issue

# Curated names (FR + EN). Values are tuned for presentation use, not CSS keywords.
COLOR_NAMES: dict[str, str] = {
    # neutrals
    "blanc": "#FFFFFF", "white": "#FFFFFF", "blanc casse": "#F6F4EE", "off-white": "#F6F4EE",
    "off white": "#F6F4EE", "ivoire": "#F7F2E7", "ivory": "#F7F2E7", "creme": "#F4EBD9",
    "cream": "#F4EBD9", "sable": "#E8DCC4", "sand": "#E8DCC4", "beige": "#E9DFCC",
    "noir": "#0E0E10", "black": "#0E0E10", "anthracite": "#2B2E33", "charcoal": "#2B2E33",
    "gris": "#6B7078", "gray": "#6B7078", "grey": "#6B7078", "gris clair": "#E4E5E7",
    "light gray": "#E4E5E7", "ardoise": "#3E4C59", "slate": "#3E4C59", "argent": "#B8BCC2",
    "silver": "#B8BCC2", "graphite": "#383A3F",
    # blues
    "bleu": "#1F5FD1", "blue": "#1F5FD1", "bleu nuit": "#12213F", "midnight blue": "#12213F",
    "navy": "#14254A", "marine": "#14254A", "bleu marine": "#14254A", "navy blue": "#14254A",
    "bleu roi": "#2346C8", "royal blue": "#2346C8", "bleu ciel": "#7CB7E8", "sky blue": "#7CB7E8",
    "bleu canard": "#0E6670", "bleu petrole": "#0F4C5C", "petrol": "#0F4C5C", "teal": "#0E7C7B",
    "sarcelle": "#0E7C7B", "turquoise": "#12A4A0", "cyan": "#0FA3C9", "pervenche": "#6E7FE8",
    "periwinkle": "#6E7FE8", "indigo": "#3B2F9E", "cobalt": "#0047AB", "azur": "#2F7DE1",
    "azure": "#2F7DE1",
    # greens
    "vert": "#1E8E4E", "green": "#1E8E4E", "vert profond": "#0F4D3A", "deep green": "#0F4D3A",
    "dark green": "#0F4D3A", "vert sapin": "#164032", "forest green": "#1F4D2F", "sapin": "#164032",
    "emeraude": "#0F8A5F", "emerald": "#0F8A5F", "olive": "#6B7A2A", "kaki": "#7A7547",
    "khaki": "#7A7547", "menthe": "#5CC9A7", "mint": "#5CC9A7", "sauge": "#8FA88A", "sage": "#8FA88A",
    "vert d'eau": "#9FD8CB", "lime": "#8BC34A", "citron vert": "#8BC34A",
    # reds / pinks
    "rouge": "#E10A1E", "red": "#E10A1E", "bordeaux": "#7A1F2B", "burgundy": "#7A1F2B",
    "grenat": "#7B1E2E", "carmin": "#B5132B", "crimson": "#C8102E", "corail": "#F2665A",
    "coral": "#F2665A", "rose": "#E0457B", "pink": "#E0457B", "framboise": "#C72C5B",
    "raspberry": "#C72C5B", "fuchsia": "#C2187A", "magenta": "#C2187A", "saumon": "#F08A6E",
    "salmon": "#F08A6E", "terracotta": "#C4643E", "brique": "#A8442E", "brick": "#A8442E",
    "rouille": "#A5522A", "rust": "#A5522A",
    # oranges / yellows / browns
    "orange": "#F26A1B", "ambre": "#E59A1B", "amber": "#E59A1B", "jaune": "#F2C230",
    "yellow": "#F2C230", "moutarde": "#C9A227", "mustard": "#C9A227", "or": "#C9A13B",
    "gold": "#C9A13B", "dore": "#C9A13B", "golden": "#C9A13B", "ocre": "#C58B2B", "ochre": "#C58B2B",
    "cuivre": "#B36A3C", "copper": "#B36A3C", "bronze": "#9C6B30", "marron": "#6B4423",
    "brown": "#6B4423", "chocolat": "#4A2E1F", "chocolate": "#4A2E1F", "caramel": "#B9773A",
    "peche": "#F5B08A", "peach": "#F5B08A",
    # purples
    "violet": "#6A3FD4", "purple": "#6A3FD4", "lavande": "#9C8FE0", "lavender": "#9C8FE0",
    "bleu ardoise": "#3D5A80", "slate blue": "#3D5A80", "rouge bordeaux": "#7A1F2B", "rose poudre": "#E8C4C4", "powder pink": "#E8C4C4",
    "vieux rose": "#C08081", "bleu acier": "#46647E", "steel blue": "#46647E",
    "prune": "#5B2A55", "plum": "#5B2A55", "aubergine": "#3F1D3C", "mauve": "#9A6FB0",
    "lilas": "#B49AD8", "lilac": "#B49AD8", "pourpre": "#6E1E5A",
}

_ACCENTS = str.maketrans("àâäáãéèêëíìîïóòôöõúùûüçñ", "aaaaaeeeeiiiiooooouuuucn")
_FILLER = re.compile(r"\b(et|and|avec|with|plus|un|une|du|de la|des|le|la|les|the|a|en|tons?|"
                     r"couleurs?|colou?rs?|palette|theme|thème|fond|background|accent|accents|"
                     r"principal|principale|secondaire|secondary|primary|touches?)\b")


@dataclass(frozen=True)
class Color:
    r: float
    g: float
    b: float

    @staticmethod
    def hex(h: str) -> "Color":
        h = h.strip().lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
            raise ValueError(f"invalid hex colour: {h}")
        return Color(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)

    def to_hex(self) -> str:
        return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02X}" for c in (self.r, self.g, self.b))

    def lum(self) -> float:
        def ch(c: float) -> float:
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(self.r) + 0.7152 * ch(self.g) + 0.0722 * ch(self.b)

    def hls(self) -> tuple[float, float, float]:
        return colorsys.rgb_to_hls(self.r, self.g, self.b)

    @staticmethod
    def from_hls(h: float, l: float, s: float) -> "Color":
        return Color(*colorsys.hls_to_rgb(h % 1, max(0, min(1, l)), max(0, min(1, s))))

    def chroma(self) -> float:
        return max(self.r, self.g, self.b) - min(self.r, self.g, self.b)

    def mix(self, other: "Color", t: float) -> "Color":
        return Color(*(a + (b - a) * t for a, b in zip((self.r, self.g, self.b), (other.r, other.g, other.b))))

    def with_l(self, l: float) -> "Color":
        h, _, s = self.hls()
        return Color.from_hls(h, l, s)

    def rgba(self, a: float) -> str:
        return f"rgba({round(self.r*255)},{round(self.g*255)},{round(self.b*255)},{a})"


def contrast(a: Color, b: Color) -> float:
    la, lb = a.lum(), b.lum()
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def adjust_for_contrast(fg: Color, bg: Color, target: float) -> Color:
    """Move fg lightness away from bg until contrast >= target (keeps hue/saturation)."""
    if contrast(fg, bg) >= target:
        return fg
    h, l, s = fg.hls()
    darker = bg.lum() > 0.18
    lo, hi = (0.0, l) if darker else (l, 1.0)
    best = Color.from_hls(h, 0.0 if darker else 1.0, s)
    for _ in range(30):
        mid = (lo + hi) / 2
        c = Color.from_hls(h, mid, s)
        if contrast(c, bg) >= target:
            best = c
            if darker:
                lo = mid
            else:
                hi = mid
        else:
            if darker:
                hi = mid
            else:
                lo = mid
    return best


def parse_color(token: str) -> Color | None:
    t = token.strip()
    m = re.search(r"#?\b([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", t)
    if t.startswith("#") and m:
        return Color.hex(m.group(1))
    m = re.fullmatch(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", t)
    if m:
        return Color(*(int(x) / 255 for x in m.groups()))
    key = t.lower().translate(_ACCENTS).strip(" .;:")
    key = re.sub(r"\s+", " ", key)
    if key in COLOR_NAMES:
        return Color.hex(COLOR_NAMES[key])
    if m and re.fullmatch(r"[0-9a-fA-F]{6}", t):
        return Color.hex(t)
    return None


def parse_palette(spec: str | list[str] | None) -> tuple[list[Color], list[str]]:
    """Extract colours from free text or a list. Returns (colours, unrecognised tokens)."""
    if not spec:
        return [], []
    items = spec if isinstance(spec, list) else [spec]
    colors: list[Color] = []
    unknown: list[str] = []
    for item in items:
        text = str(item)
        # hex first
        for hx in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", text):
            colors.append(Color.hex(hx))
        text = re.sub(r"#[0-9a-fA-F]{3,6}\b", " ", text)
        for rgb in re.findall(r"rgb\([^)]*\)", text):
            c = parse_color(rgb)
            if c:
                colors.append(c)
        text = re.sub(r"rgb\([^)]*\)", " ", text)
        norm = text.lower().translate(_ACCENTS)
        # tone modifiers: "deep teal", "bleu fonce", "light blue", "vert pale" -> adjusted copies
        def _mod(m, word=None, col=None):
            word, col = word or m.group(1), col or m.group(2)
            if m.group(0).strip() in COLOR_NAMES:  # curated compound name ("vert profond")
                return m.group(0)
            c = parse_color(col)
            if not c:
                return m.group(0)
            h, l, s_ = c.hls()
            darker = word in ("deep", "dark", "fonce", "profond", "sombre", "nuit")
            c2 = Color.from_hls(h, l * 0.6 if darker else l + (0.92 - l) * 0.6, s_)
            colors.append(c2)
            return " , "
        mods = r"(deep|dark|light|pale|fonce|profond|sombre|clair|pale)"
        names = "|".join(sorted((re.escape(k) for k in COLOR_NAMES), key=len, reverse=True))
        norm = re.sub(rf"\b{mods}\s+({names})\b", _mod, norm)
        norm = re.sub(rf"\b({names})\s+(fonce|profond|sombre|clair|pale)\b", lambda m: _mod(m, m.group(2), m.group(1)), norm)
        norm = _FILLER.sub(",", norm)
        for chunk in re.split(r"[,/;+&|]|\s{2,}", norm):
            chunk = re.sub(r"\s+", " ", chunk).strip(" .:-")
            if not chunk:
                continue
            c = parse_color(chunk)
            if c:
                colors.append(c)
                continue
            # greedy longest-match on words ("bleu nuit blanc" -> bleu nuit, blanc)
            words = chunk.split()
            i = 0
            while i < len(words):
                for j in range(len(words), i, -1):
                    c = parse_color(" ".join(words[i:j]))
                    if c:
                        colors.append(c)
                        i = j
                        break
                else:
                    unknown.append(words[i])
                    i += 1
    # de-duplicate, keep order
    seen, uniq = set(), []
    for c in colors:
        if c and c.to_hex() not in seen:
            seen.add(c.to_hex())
            uniq.append(c)
    return uniq, unknown


# --------------------------------------------------------------------------- style grammars
STYLES = {
    # name: (display font stack, radius, card shadow, title weight, description)
    "consulting": dict(display="sans", radius=14, shadow=1, weight=750, cards="elevated",
                       doc="grille forte, titres-affirmations, preuves et tableaux"),
    "academic": dict(display="serif", radius=6, shadow=0, weight=600, cards="outlined",
                     doc="hiérarchie claire, méthodes/résultats, légendes et citations"),
    "technical": dict(display="sans", radius=10, shadow=1, weight=700, cards="outlined",
                      doc="frontières explicites, données, connecteurs et états réels"),
    "product": dict(display="sans", radius=20, shadow=2, weight=750, cards="elevated",
                    doc="démo, parcours, maquettes identifiées comme illustratives"),
    "finance": dict(display="sans", radius=8, shadow=0, weight=700, cards="ruled",
                    doc="unités, périodes, écarts, décision ; densité contrôlée"),
    "editorial": dict(display="serif", radius=2, shadow=0, weight=600, cards="ruled",
                      doc="asymétrie maîtrisée, typographie expressive, espace négatif"),
}

FONT_STACKS = {
    "sans": '"Inter", "InterVariable", system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
    "serif": '"Iowan Old Style", "Charter", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, "Times New Roman", serif',
    "mono": 'ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, "Liberation Mono", monospace',
}

DEFAULT_PALETTES = {
    "consulting": ["#0E0E10", "#F7F7F5", "#E10A1E"],
    "academic": ["#1D2B36", "#F6F3EC", "#0B7A65"],
    "technical": ["#1B1F27", "#F4F5F7", "#2E5BFF"],
    "product": ["#16133A", "#F7F6FB", "#6A3FD4"],
    "finance": ["#14254A", "#F7F7F4", "#C9A13B"],
    "editorial": ["#1A1A1A", "#F3EFE7", "#C4643E"],
}


@dataclass
class Theme:
    style: str
    mode: str
    roles: dict[str, str]
    series: list[str]
    fonts: dict[str, str]
    radius: int
    shadow: int
    title_weight: int
    cards: str
    source_colors: list[str]
    report: list[Issue] = field(default_factory=list)
    contrasts: dict[str, float] = field(default_factory=dict)
    font_face_css: str = ""

    def css_vars(self) -> str:
        sh = {
            0: "none",
            1: "0 1px 2px rgba(15,18,25,.05), 0 10px 30px rgba(15,18,25,.07)",
            2: "0 2px 4px rgba(15,18,25,.05), 0 18px 44px rgba(15,18,25,.10)",
        }[self.shadow if self.mode == "light" else 0]
        lines = [f"--{k}:{v}" for k, v in self.roles.items()]
        lines += [f"--s{i+1}:{c}" for i, c in enumerate(self.series)]
        lines += [f"--font:{self.fonts['sans']}", f"--display:{self.fonts['display']}",
                  f"--mono:{self.fonts['mono']}", f"--radius:{self.radius}px", f"--shadow:{sh}",
                  f"--title-weight:{self.title_weight}"]
        return ":root{" + ";".join(lines) + "}"


def _is_neutral(c: Color) -> bool:
    return c.chroma() < 0.12


def build_theme(theme_spec: dict | None, *, language: str = "fr") -> Theme:
    """Derive a complete, contrast-checked theme from the user's free-form colours."""
    spec = theme_spec or {}
    style = spec.get("style") or "consulting"
    if style not in STYLES:
        style = "consulting"
    st = STYLES[style]
    raw = spec.get("colors")
    colors, unknown = parse_palette(raw)
    report: list[Issue] = []
    if unknown:
        report.append(Issue("warning", "theme", f"Couleurs non reconnues ignorées : {', '.join(unknown)}",
                            "$.theme.colors", suggestion="Utiliser un code hexadécimal (#RRGGBB)."))
    source = [c.to_hex() for c in colors]
    if not colors:
        colors = [Color.hex(h) for h in DEFAULT_PALETTES[style]]
        report.append(Issue("info", "theme", f"Aucune couleur fournie : palette « {style} » par défaut.", "$.theme.colors"))

    mode = spec.get("mode") or "light"
    lights = sorted([c for c in colors if c.lum() > 0.62], key=lambda c: -c.lum())
    darks = sorted([c for c in colors if c.lum() < 0.06], key=lambda c: c.lum())
    chromatic = sorted([c for c in colors if not _is_neutral(c)], key=lambda c: -c.chroma())

    # Accent: most saturated colour that is not the paper. If none, derive from the darkest hue.
    accent = next((c for c in chromatic if 0.05 <= c.lum() <= 0.62), None)
    ink = None
    if darks:
        ink = darks[0]
    if accent is None and chromatic:
        cand = chromatic[0]
        if cand.lum() < 0.05:
            # A deep colour (navy, bordeaux, forest green) is an identity colour for ink and dark
            # surfaces; derive a brighter sibling of the same hue so highlights stay visible.
            ink = cand
            h, _, s = cand.hls()
            accent = Color.from_hls(h, 0.42, max(0.6, min(1.0, s * 1.2)))
            report.append(Issue("info", "theme", f"Couleur profonde {cand.to_hex()} utilisée pour le texte et les aplats ; "
                                f"accent dérivé {accent.to_hex()} de même teinte.", "$.theme.colors"))
        else:
            accent = cand
    if accent is None:
        base = ink or (colors[0] if colors else Color.hex("#1D2B36"))
        h, l, s = base.hls()
        if s < 0.08:  # pure greys/black only -> classic red editorial accent is too opinionated; use blue-grey
            accent = Color.hex("#2F5BEA") if not lights or lights[0].chroma() < 0.05 else Color.from_hls(lights[0].hls()[0], 0.42, 0.7)
        else:
            accent = Color.from_hls(h, 0.45, min(1.0, s * 1.35 + 0.15))
        report.append(Issue("info", "theme", "Aucune couleur vive : accent dérivé de la teinte principale.", "$.theme.colors"))
    if ink is None and accent is not None:
        # a second chromatic colour becomes the identity of text and dark surfaces
        sec = next((c for c in chromatic if c != accent and c.lum() < 0.45
                    and abs(((c.hls()[0] - accent.hls()[0]) + 0.5) % 1 - 0.5) > 0.06), None)
        if sec is not None:
            h, l, s_ = sec.hls()
            ink = Color.from_hls(h, min(l, 0.16), min(1.0, s_ * 0.9))
            report.append(Issue("info", "theme", f"{sec.to_hex()} assombrie en {ink.to_hex()} pour le texte et les aplats sombres.", "$.theme.colors"))
    if ink is None or ink == accent:
        # ink = very dark version of the accent hue (keeps palette identity)
        h, _, s = accent.hls()
        ink = Color.from_hls(h, 0.09, min(0.55, s * 0.6))
    if contrast(accent, ink) < 2.0:
        # Highlights must stay distinguishable from body text: lift the accent within its hue
        # while keeping it readable on a light paper.
        h, l, s_ = accent.hls()
        for step in range(1, 30):
            cand = Color.from_hls(h, l + step * 0.015, min(1.0, s_ * 1.05))
            if contrast(cand, ink) >= 2.0 or contrast(cand, Color.hex("#F7F7F5")) < 4.6:
                break
            accent = cand
        accent = cand if contrast(cand, Color.hex("#F7F7F5")) >= 4.5 else accent
    paper = lights[0] if lights else None
    if paper is not None and paper.lum() < 0.80:
        paper = paper.mix(Color.hex("#FFFFFF"), 0.45)  # keep the user's tint, airier for projection
    if paper is None:
        h, _, s = (paper or accent).hls()
        paper = Color.from_hls(h, 0.968, min(0.22, s * 0.25))
    if mode == "dark":
        bg = ink
        text = paper if paper.lum() > 0.85 else Color.hex("#F5F5F2")
        surface = ink.mix(Color.hex("#FFFFFF"), 0.07)
        surface2 = ink.mix(Color.hex("#FFFFFF"), 0.12)
        inverse = paper
        inverse_text = ink
    else:
        bg = paper
        text = ink if contrast(ink, paper) >= 7 else adjust_for_contrast(ink, paper, 7)
        surface = Color.hex("#FFFFFF") if paper.lum() < 0.985 else paper.mix(Color.hex("#000000"), 0.025)
        surface2 = paper.mix(text, 0.05)
        inverse = ink
        inverse_text = Color.hex("#FFFFFF")

    muted = adjust_for_contrast(text.mix(bg, 0.45), surface if mode == "light" else bg, 4.6)
    muted = adjust_for_contrast(muted, bg, 4.6)
    muted = adjust_for_contrast(muted, surface2, 4.6)
    soft = text.mix(bg, 0.72)
    line = text.mix(bg, 0.86)
    track = text.mix(bg, 0.9)

    # accent text variant: >= 4.5 on bg and surface (titles are large, but accent is also used small)
    accent_text = adjust_for_contrast(adjust_for_contrast(adjust_for_contrast(accent, bg, 4.6), surface, 4.6), surface2, 4.6)
    accent_on = Color.hex("#FFFFFF") if contrast(Color.hex("#FFFFFF"), accent) >= contrast(ink, accent) else ink
    if contrast(accent_on, accent) < 4.6 and accent_on is ink:
        accent_on = adjust_for_contrast(ink, accent, 4.6)  # darker ink keeps small text on accent readable
    if contrast(accent_on, accent) < 4.5:
        report.append(Issue("info", "theme", "Texte sur aplat d'accent : contraste < 4,5 ; réservé aux grands textes.", "$.theme"))
    # accent on dark surfaces
    accent_dark = adjust_for_contrast(adjust_for_contrast(accent, inverse, 4.6), inverse.mix(Color.hex("#FFFFFF"), 0.09), 4.6)
    if contrast(accent, bg) < 3:
        report.append(Issue("info", "theme",
                            f"L'accent {accent.to_hex()} est trop clair pour du texte sur le fond ; "
                            f"il reste en aplat décoratif et {accent_text.to_hex()} porte le texte.", "$.theme.colors"))

    # semantic positive / negative, kept distinct from accent hue
    ah = accent.hls()[0]
    pos = Color.hex("#1E9E5A")
    neg = Color.hex("#D7263D")
    if abs(((ah - 0.0) + 0.5) % 1 - 0.5) < 0.05:  # accent is red -> negative reuses accent
        neg = accent
    if abs(((ah - pos.hls()[0]) + 0.5) % 1 - 0.5) < 0.06:  # accent is green
        pos = accent
    green = next((c for c in chromatic if c != accent and 0.22 <= c.hls()[0] <= 0.5 and c.chroma() > 0.2), None)
    if green is not None:
        pos = green  # a user green/mint/teal carries "positive" so the palette stays recognisable
    pos_t = adjust_for_contrast(pos, surface, 4.6)
    pos_fill = adjust_for_contrast(pos, Color.hex("#FFFFFF"), 4.6)  # white text on positive fills
    neg_t = adjust_for_contrast(neg, surface, 4.5)

    # categorical series: accent, ink, secondary user colour, neutral greys
    secondary = next((c for c in chromatic if c != accent and c.lum() < 0.7 and contrast(c, text) > 1.6
                      and contrast(c, accent) > 1.3), None)
    series = [accent, text if mode == "light" else Color.hex("#D9DCE1")]
    if secondary:
        series.append(secondary)
    series += [text.mix(bg, 0.45), accent.mix(bg, 0.5), text.mix(bg, 0.7)]

    roles = {
        "bg": bg, "surface": surface, "surface2": surface2, "text": text, "muted": muted,
        "soft": soft, "line": line, "track": track, "accent": accent, "accentText": accent_text,
        "accentOn": accent_on, "accentSoft": accent.mix(bg, 0.86), "accentDark": accent_dark,
        "inverse": inverse, "inverseText": inverse_text, "inverseMuted": inverse_text.mix(inverse, 0.32),
        "inverseLine": inverse_text.mix(inverse, 0.82), "inverseSurface": inverse.mix(inverse_text, 0.09),
        "inverseSurface2": inverse.mix(inverse_text, 0.15), "positive": pos, "positiveText": pos_t, "positiveFill": pos_fill,
        "negative": neg, "negativeText": neg_t,
    }
    contrasts = {
        "text/bg": contrast(text, bg), "muted/bg": contrast(muted, bg), "muted/surface": contrast(muted, surface),
        "accentText/bg": contrast(accent_text, bg), "accentText/surface": contrast(accent_text, surface),
        "accentOn/accent": contrast(accent_on, accent), "inverseText/inverse": contrast(inverse_text, inverse),
        "accentDark/inverse": contrast(accent_dark, inverse), "positiveText/surface": contrast(pos_t, surface),
        "negativeText/surface": contrast(neg_t, surface),
    }
    for k, v in contrasts.items():
        need = 3.0 if k == "accentOn/accent" else 4.5
        if v < need:
            report.append(Issue("warning", "contrast", f"Contraste {k} = {v:.2f} < {need}", "$.theme"))

    fonts = {"sans": FONT_STACKS["sans"], "mono": FONT_STACKS["mono"],
             "display": FONT_STACKS["serif" if st["display"] == "serif" else "sans"]}
    font = spec.get("font")
    if isinstance(font, str) and font in ("sans", "serif"):
        fonts["display"] = FONT_STACKS[font]
    return Theme(style=style, mode=mode, roles={k: v.to_hex() for k, v in roles.items()},
                 series=[c.to_hex() for c in series], fonts=fonts, radius=st["radius"],
                 shadow=st["shadow"], title_weight=st["weight"], cards=st["cards"],
                 source_colors=source, report=report, contrasts={k: round(v, 2) for k, v in contrasts.items()})
