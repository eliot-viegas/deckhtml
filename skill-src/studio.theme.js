/* DeckHTML theme — JavaScript port of deckhtml/theme.py (colour parsing, semantic roles, contrast).
   Kept byte-for-byte equivalent: tests/test_qa_regressions.py compares both on many palettes. */
const DeckTheme = (() => {
  'use strict';
  const NAMES = %%COLOR_NAMES%%;
  const DEFAULTS = %%DEFAULT_PALETTES%%;
  const STYLES = %%STYLES%%;
  const FONTS = %%FONT_STACKS%%;
  const ACC_FROM = 'àâäáãéèêëíìîïóòôöõúùûüçñ', ACC_TO = 'aaaaaeeeeiiiiooooouuuucn';
  const deaccent = s => [...s].map(c => { const i = ACC_FROM.indexOf(c); return i < 0 ? c : ACC_TO[i]; }).join('');
  const FILLER = /\b(et|and|avec|with|plus|un|une|du|de la|des|le|la|les|the|a|en|tons?|couleurs?|colou?rs?|palette|theme|thème|fond|background|accent|accents|principal|principale|secondaire|secondary|primary|touches?)\b/g;
  const mod1 = x => ((x % 1) + 1) % 1;
  // Python round(): half to even
  const pyround = x => { const f = Math.floor(x), d = x - f; if (d > 0.5) return f + 1; if (d < 0.5) return f; return f % 2 === 0 ? f : f + 1; };

  class Color {
    constructor(r, g, b) { this.r = r; this.g = g; this.b = b; }
    static hex(h) {
      h = h.trim().replace(/^#+/, '');
      if (h.length === 3) h = [...h].map(c => c + c).join('');
      if (!/^[0-9a-fA-F]{6}$/.test(h)) throw new Error('invalid hex colour: ' + h);
      return new Color(parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255);
    }
    toHex() { return '#' + [this.r, this.g, this.b].map(c => pyround(Math.max(0, Math.min(1, c)) * 255).toString(16).toUpperCase().padStart(2, '0')).join(''); }
    lum() { const ch = c => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)); return 0.2126 * ch(this.r) + 0.7152 * ch(this.g) + 0.0722 * ch(this.b); }
    hls() {
      const { r, g, b } = this, maxc = Math.max(r, g, b), minc = Math.min(r, g, b), sumc = maxc + minc, rangec = maxc - minc, l = sumc / 2;
      if (minc === maxc) return [0, l, 0];
      const s = l <= 0.5 ? rangec / sumc : rangec / (2 - maxc - minc);
      const rc = (maxc - r) / rangec, gc = (maxc - g) / rangec, bc = (maxc - b) / rangec;
      let h = r === maxc ? bc - gc : g === maxc ? 2 + rc - bc : 4 + gc - rc;
      return [mod1(h / 6), l, s];
    }
    static fromHls(h, l, s) {
      h = mod1(h); l = Math.max(0, Math.min(1, l)); s = Math.max(0, Math.min(1, s));
      if (s === 0) return new Color(l, l, l);
      const m2 = l <= 0.5 ? l * (1 + s) : l + s - l * s, m1 = 2 * l - m2;
      const v = hue => { hue = mod1(hue); if (hue < 1 / 6) return m1 + (m2 - m1) * hue * 6; if (hue < 0.5) return m2; if (hue < 2 / 3) return m1 + (m2 - m1) * (2 / 3 - hue) * 6; return m1; };
      return new Color(v(h + 1 / 3), v(h), v(h - 1 / 3));
    }
    chroma() { return Math.max(this.r, this.g, this.b) - Math.min(this.r, this.g, this.b); }
    mix(o, t) { return new Color(this.r + (o.r - this.r) * t, this.g + (o.g - this.g) * t, this.b + (o.b - this.b) * t); }
    eq(o) { return !!o && this.r === o.r && this.g === o.g && this.b === o.b; }
  }
  const WHITE = () => Color.hex('#FFFFFF');
  const contrast = (a, b) => { const la = a.lum(), lb = b.lum(); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); };
  function adjust(fg, bg, target) {
    if (contrast(fg, bg) >= target) return fg;
    const [h, l, s] = fg.hls(), darker = bg.lum() > 0.18;
    let lo = darker ? 0 : l, hi = darker ? l : 1, best = Color.fromHls(h, darker ? 0 : 1, s);
    for (let i = 0; i < 30; i++) {
      const mid = (lo + hi) / 2, c = Color.fromHls(h, mid, s);
      if (contrast(c, bg) >= target) { best = c; if (darker) lo = mid; else hi = mid; }
      else if (darker) hi = mid; else lo = mid;
    }
    return best;
  }
  function parseColor(token) {
    const t = token.trim();
    let m = /#?\b([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b/.exec(t);
    if (t.startsWith('#') && m) return Color.hex(m[1]);
    const rgb = /^rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)$/.exec(t);
    if (rgb) return new Color(+rgb[1] / 255, +rgb[2] / 255, +rgb[3] / 255);
    let key = deaccent(t.toLowerCase()).replace(/^[ .;:]+|[ .;:]+$/g, '').replace(/\s+/g, ' ');
    if (Object.prototype.hasOwnProperty.call(NAMES, key)) return Color.hex(NAMES[key]);
    if (m && /^[0-9a-fA-F]{6}$/.test(t)) return Color.hex(t);
    return null;
  }
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const NAME_RE = Object.keys(NAMES).sort((a, b) => b.length - a.length).map(esc).join('|');
  function parsePalette(spec) {
    if (!spec || (Array.isArray(spec) && !spec.length)) return [[], []];
    const items = Array.isArray(spec) ? spec : [spec];
    const colors = [], unknown = [];
    for (const item of items) {
      let text = String(item);
      for (const hx of text.match(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g) || []) colors.push(Color.hex(hx));
      text = text.replace(/#[0-9a-fA-F]{3,6}\b/g, ' ');
      for (const rgb of text.match(/rgb\([^)]*\)/g) || []) { const c = parseColor(rgb); if (c) colors.push(c); }
      text = text.replace(/rgb\([^)]*\)/g, ' ');
      let norm = deaccent(text.toLowerCase());
      const mod = (whole, word, col) => {
        if (Object.prototype.hasOwnProperty.call(NAMES, whole.trim())) return whole;
        const c = parseColor(col);
        if (!c) return whole;
        const [h, l, s] = c.hls(), darker = ['deep', 'dark', 'fonce', 'profond', 'sombre', 'nuit'].includes(word);
        colors.push(Color.fromHls(h, darker ? l * 0.6 : l + (0.92 - l) * 0.6, s));
        return ' , ';
      };
      const mods = '(deep|dark|light|pale|fonce|profond|sombre|clair|pale)';
      norm = norm.replace(new RegExp(`\\b${mods}\\s+(${NAME_RE})\\b`, 'g'), (w, a, b) => mod(w, a, b));
      norm = norm.replace(new RegExp(`\\b(${NAME_RE})\\s+(fonce|profond|sombre|clair|pale)\\b`, 'g'), (w, a, b) => mod(w, b, a));
      norm = norm.replace(FILLER, ',');
      for (let chunk of norm.split(/[,/;+&|]|\s{2,}/)) {
        chunk = chunk.replace(/\s+/g, ' ').replace(/^[ .:-]+|[ .:-]+$/g, '');
        if (!chunk) continue;
        const c = parseColor(chunk);
        if (c) { colors.push(c); continue; }
        const words = chunk.split(' ');
        let i = 0;
        while (i < words.length) {
          let found = false;
          for (let j = words.length; j > i; j--) {
            const c2 = parseColor(words.slice(i, j).join(' '));
            if (c2) { colors.push(c2); i = j; found = true; break; }
          }
          if (!found) { unknown.push(words[i]); i++; }
        }
      }
    }
    const seen = new Set(), uniq = [];
    for (const c of colors) if (c && !seen.has(c.toHex())) { seen.add(c.toHex()); uniq.push(c); }
    return [uniq, unknown];
  }
  const isNeutral = c => c.chroma() < 0.12;
  const hueDist = (a, b) => Math.abs(mod1(a - b + 0.5) - 0.5);
  const sortBy = (arr, key) => arr.map((c, i) => [key(c), i, c]).sort((x, y) => (x[0] - y[0]) || (x[1] - y[1])).map(x => x[2]);

  function build(spec = {}) {
    let style = spec.style || 'consulting';
    if (!STYLES[style]) style = 'consulting';
    const st = STYLES[style];
    let [colors, unknown] = parsePalette(spec.colors);
    const source = colors.map(c => c.toHex());
    if (!colors.length) colors = DEFAULTS[style].map(h => Color.hex(h));
    const mode = spec.mode || 'light';
    const lights = sortBy(colors.filter(c => c.lum() > 0.62), c => -c.lum());
    const darks = sortBy(colors.filter(c => c.lum() < 0.06), c => c.lum());
    const chromatic = sortBy(colors.filter(c => !isNeutral(c)), c => -c.chroma());
    let accent = chromatic.find(c => c.lum() >= 0.05 && c.lum() <= 0.62) || null, ink = null;
    if (darks.length) ink = darks[0];
    if (accent === null && chromatic.length) {
      const cand = chromatic[0];
      if (cand.lum() < 0.05) { ink = cand; const [h, , s] = cand.hls(); accent = Color.fromHls(h, 0.42, Math.max(0.6, Math.min(1, s * 1.2))); }
      else accent = cand;
    }
    if (accent === null) {
      const base = ink || (colors.length ? colors[0] : Color.hex('#1D2B36'));
      const [h, , s] = base.hls();
      if (s < 0.08) accent = (!lights.length || lights[0].chroma() < 0.05) ? Color.hex('#2F5BEA') : Color.fromHls(lights[0].hls()[0], 0.42, 0.7);
      else accent = Color.fromHls(h, 0.45, Math.min(1, s * 1.35 + 0.15));
    }
    if (ink === null && accent !== null) {
      const sec = chromatic.find(c => !c.eq(accent) && c.lum() < 0.45 && hueDist(c.hls()[0], accent.hls()[0]) > 0.06);
      if (sec) { const [h, l, s] = sec.hls(); ink = Color.fromHls(h, Math.min(l, 0.16), Math.min(1, s * 0.9)); }
    }
    if (ink === null || ink.eq(accent)) { const [h, , s] = accent.hls(); ink = Color.fromHls(h, 0.09, Math.min(0.55, s * 0.6)); }
    if (contrast(accent, ink) < 2.0) {
      const [h, l, s] = accent.hls(), paperRef = Color.hex('#F7F7F5');
      let cand = accent;
      for (let step = 1; step < 30; step++) {
        cand = Color.fromHls(h, l + step * 0.015, Math.min(1, s * 1.05));
        if (contrast(cand, ink) >= 2.0 || contrast(cand, paperRef) < 4.6) break;
        accent = cand;
      }
      accent = contrast(cand, paperRef) >= 4.5 ? cand : accent;
    }
    let paper = lights.length ? lights[0] : null;
    if (paper !== null && paper.lum() < 0.80) paper = paper.mix(WHITE(), 0.45);
    if (paper === null) { const [h, , s] = accent.hls(); paper = Color.fromHls(h, 0.968, Math.min(0.22, s * 0.25)); }
    let bg, text, surface, surface2, inverse, inverseText;
    if (mode === 'dark') {
      bg = ink; text = paper.lum() > 0.85 ? paper : Color.hex('#F5F5F2');
      surface = ink.mix(WHITE(), 0.07); surface2 = ink.mix(WHITE(), 0.12); inverse = paper; inverseText = ink;
    } else {
      bg = paper; text = contrast(ink, paper) >= 7 ? ink : adjust(ink, paper, 7);
      surface = paper.lum() < 0.985 ? WHITE() : paper.mix(Color.hex('#000000'), 0.025);
      surface2 = paper.mix(text, 0.05); inverse = ink; inverseText = WHITE();
    }
    let muted = adjust(text.mix(bg, 0.45), mode === 'light' ? surface : bg, 4.6);
    muted = adjust(muted, bg, 4.6); muted = adjust(muted, surface2, 4.6);
    const soft = text.mix(bg, 0.72), line = text.mix(bg, 0.86), track = text.mix(bg, 0.9);
    const accentText = adjust(adjust(adjust(accent, bg, 4.6), surface, 4.6), surface2, 4.6);
    let accentOn = contrast(WHITE(), accent) >= contrast(ink, accent) ? WHITE() : ink;
    if (contrast(accentOn, accent) < 4.6 && accentOn === ink) accentOn = adjust(ink, accent, 4.6);
    const accentDark = adjust(adjust(accent, inverse, 4.6), inverse.mix(WHITE(), 0.09), 4.6);
    const ah = accent.hls()[0];
    let pos = Color.hex('#1E9E5A'), neg = Color.hex('#D7263D');
    if (hueDist(ah, 0) < 0.05) neg = accent;
    if (hueDist(ah, pos.hls()[0]) < 0.06) pos = accent;
    const green = chromatic.find(c => !c.eq(accent) && c.hls()[0] >= 0.22 && c.hls()[0] <= 0.5 && c.chroma() > 0.2);
    if (green) pos = green;
    const posT = adjust(pos, surface, 4.6), posFill = adjust(pos, WHITE(), 4.6), negT = adjust(neg, surface, 4.5);
    const secondary = chromatic.find(c => !c.eq(accent) && c.lum() < 0.7 && contrast(c, text) > 1.6 && contrast(c, accent) > 1.3);
    const series = [accent, mode === 'light' ? text : Color.hex('#D9DCE1')];
    if (secondary) series.push(secondary);
    series.push(text.mix(bg, 0.45), accent.mix(bg, 0.5), text.mix(bg, 0.7));
    const roles = {
      bg, surface, surface2, text, muted, soft, line, track, accent, accentText, accentOn, accentSoft: accent.mix(bg, 0.86), accentDark,
      inverse, inverseText, inverseMuted: inverseText.mix(inverse, 0.32), inverseLine: inverseText.mix(inverse, 0.82),
      inverseSurface: inverse.mix(inverseText, 0.09), inverseSurface2: inverse.mix(inverseText, 0.15), positive: pos, positiveText: posT,
      positiveFill: posFill, negative: neg, negativeText: negT,
    };
    const hexRoles = Object.fromEntries(Object.entries(roles).map(([k, v]) => [k, v.toHex()]));
    const fonts = { sans: FONTS.sans, mono: FONTS.mono, display: FONTS[st.display === 'serif' ? 'serif' : 'sans'] };
    if (spec.font === 'sans' || spec.font === 'serif') fonts.display = FONTS[spec.font];
    const shadow = { 0: 'none', 1: '0 1px 2px rgba(15,18,25,.05), 0 10px 30px rgba(15,18,25,.07)', 2: '0 2px 4px rgba(15,18,25,.05), 0 18px 44px rgba(15,18,25,.10)' }[mode === 'light' ? st.shadow : 0];
    const lines = Object.entries(hexRoles).map(([k, v]) => `--${k}:${v}`)
      .concat(series.map((c, i) => `--s${i + 1}:${c.toHex()}`))
      .concat([`--font:${fonts.sans}`, `--display:${fonts.display}`, `--mono:${fonts.mono}`, `--radius:${st.radius}px`, `--shadow:${shadow}`, `--title-weight:${st.weight}`]);
    const colourLines = lines.filter(l => !/^--(font|display|mono|radius|shadow|title-weight)/.test(l));
    return { roles: hexRoles, source, unknown, css: ':root{' + lines.join(';') + '}', colours: ':root{' + colourLines.join(';') + '}' };
  }
  return { build, Color, contrast, adjust, parsePalette: s => parsePalette(s).map((x, i) => (i ? x : x.map(c => c.toHex()))) };
})();
