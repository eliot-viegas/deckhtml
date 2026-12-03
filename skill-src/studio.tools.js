// ---------------------------------------------------------------- Studio tools: auto-fix, editing, slide order, exports
const PPTX = %%PPTX%%;
const liveSlides = () => [...frame.contentDocument.querySelectorAll('#stage > .slide')];
const parseSlide = i => new DOMParser().parseFromString('<!doctype html><body>' + deck.slides[i], 'text/html').body.firstElementChild;
const indexIn = (slide, el) => [...slide.querySelectorAll('*')].indexOf(el);
const rgbOf = c => { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return null; const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
const toColor = o => new DeckTheme.Color(o.r / 255, o.g / 255, o.b / 255);

function refreshTools() {
  const ready = !!deck && !busy && results.length > 0;
  ['autofix', 'edit', 'x-pdf', 'x-png', 'x-pptx'].forEach(id => { $(id).disabled = !ready; });
  $('edit').textContent = T(editing ? 'save' : 'edit');
  $('edit-cancel').hidden = !editing;
  $('edit-help').hidden = !editing;
}

// 1. automatic repairs: diagram labels below 16 px and text below the contrast floor; reverted per slide if anything gets worse
function autoFix() {
  const w = frame.contentWindow, probe = new w.Function('return (' + PROBE + ')')();
  let total = 0;
  liveSlides().forEach((s, i) => {
    w.DeckHTML.show(i); w.DeckHTML.finish();
    const beforeBad = probe({}).bad, before = beforeBad.length, ops = [];
    for (const t of s.querySelectorAll('svg text')) {
      const ctm = t.getScreenCTM(), k = ctm ? Math.hypot(ctm.a, ctm.b) : 1, fs = parseFloat(w.getComputedStyle(t).fontSize);
      if (!(fs > 0) || fs * k >= 16) continue;
      const size = +(fs * Math.min(1.6, 16.5 / (fs * k))).toFixed(1);
      ops.push({ el: t, kind: 'size', size, soft: +(fs * 14.3 / (fs * k)).toFixed(1), old: [t.getAttribute('font-size'), t.style.fontSize] });
      t.setAttribute('font-size', size); t.style.fontSize = '';
    }
    const texts = [...s.querySelectorAll('svg text'), ...[...s.querySelectorAll('*')].filter(e => !e.closest('svg,.speaker-notes')
      && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))];
    for (const e of texts) {
      const b = e.getBoundingClientRect(); if (!b.width || !b.height) continue;
      const svg = e instanceof w.SVGElement, cs = w.getComputedStyle(e), fg = rgbOf(svg ? cs.fill : cs.color); if (!fg) continue;
      let bg = null;
      for (const el of w.document.elementsFromPoint(b.left + b.width / 2, b.top + b.height / 2)) {
        if (el === e || e.contains(el) || /^(text|tspan|line|polyline|g)$/i.test(el.tagName)) continue;
        const c = w.getComputedStyle(el), v = rgbOf(el instanceof w.SVGElement && el.tagName.toLowerCase() !== 'svg' ? c.fill : c.backgroundColor);
        if (v && v.a >= 0.9) { bg = v; break; }
      }
      bg = bg || rgbOf(w.getComputedStyle(s).backgroundColor); if (!bg) continue;
      const fsz = parseFloat(cs.fontSize) * (svg && e.getScreenCTM() ? Math.hypot(e.getScreenCTM().a, e.getScreenCTM().b) : 1);
      const need = (fsz >= 24 || (fsz >= 18.5 && Number(cs.fontWeight) >= 600)) ? 3 : 4.5;
      const F = toColor(fg), B = toColor(bg);
      if (DeckTheme.contrast(F, B) >= need) continue;
      const hex = DeckTheme.adjust(F, B, need + 0.2).toHex();
      ops.push({ el: e, kind: svg ? 'fill' : 'color', hex, old: svg ? [e.getAttribute('fill'), e.style.fill] : [e.style.color] });
      if (svg) { e.setAttribute('fill', hex); e.style.fill = ''; } else e.style.color = hex;
    }
    if (!ops.length) return;
    w.DeckHTML.finish();
    // a label that now overflows or collides gets a smaller step (just above 14 px), then is left as it was
    const undo = o => { o.old[0] == null ? o.el.removeAttribute('font-size') : o.el.setAttribute('font-size', o.old[0]); o.el.style.fontSize = o.old[1]; };
    const fresh = () => probe({}).bad.filter(m => !beforeBad.includes(m));
    for (const pass of ['soft', 'undo']) {
      const nb = fresh(); if (!nb.length) break;
      for (const o of ops) if (o.kind === 'size' && nb.some(m => m.includes(o.el.textContent.trim().slice(0, 30)))) {
        if (pass === 'soft') { o.size = o.soft; o.el.setAttribute('font-size', o.size); } else { undo(o); o.kind = 'none'; }
      }
    }
    if (probe({}).bad.length > before || fresh().length) {  // made things worse (a bigger label now collides): undo this slide
      for (const o of ops.reverse()) {
        if (o.kind === 'size') { o.old[0] == null ? o.el.removeAttribute('font-size') : o.el.setAttribute('font-size', o.old[0]); o.el.style.fontSize = o.old[1]; }
        else if (o.kind === 'fill') { o.old[0] == null ? o.el.removeAttribute('fill') : o.el.setAttribute('fill', o.old[0]); o.el.style.fill = o.old[1]; }
        else o.el.style.color = o.old[0];
      }
      return;
    }
    const src = parseSlide(i), all = [...src.querySelectorAll('*')];
    for (const o of ops.filter(x => x.kind !== 'none')) {
      const d = all[indexIn(s, o.el)]; if (!d) continue;
      if (o.kind === 'size') { d.setAttribute('font-size', o.size); d.style.fontSize = ''; }
      else if (o.kind === 'fill') { d.setAttribute('fill', o.hex); d.style.fill = ''; }
      else d.style.color = o.hex;
      if (!d.getAttribute('style')) d.removeAttribute('style');
    }
    deck.slides[i] = src.outerHTML; total += ops.filter(x => x.kind !== 'none').length;
  });
  notesState = notesState.filter(n => n[1] !== 'autoFixed' && n[1] !== 'nothingToFix').concat([total ? ['fix', 'autoFixed', { n: total }] : ['bad', 'nothingToFix']]);
  if (total) rebuild(current); else { render(); show(current); }
}

// 2. light editing in the preview: click a text to change it; a diagram label opens a small dialog
const EDITABLE = /^(H1|H2|H3|H4|H5|H6|P|LI|TD|TH|SPAN|B|STRONG|EM|I|SMALL|BLOCKQUOTE|CITE|DIV|A|LABEL|FIGCAPTION|DT|DD)$/;
let edited = new Set();
function startEdit() {
  const d = frame.contentDocument; editing = true; edited = new Set();
  const st = d.createElement('style'); st.id = 'dh-edit';
  st.textContent = '[data-dh-edit]{outline:2px dashed rgba(75,67,240,.55);outline-offset:3px;cursor:text}[data-dh-edit]:focus{outline-style:solid}.slide svg text{cursor:pointer}';
  d.head.appendChild(st);
  for (const s of liveSlides()) for (const e of s.querySelectorAll('*')) {
    if (e.closest('svg,.speaker-notes,[data-dh-edit]') || !EDITABLE.test(e.tagName)) continue;
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    e.setAttribute('contenteditable', 'plaintext-only'); if (e.contentEditable !== 'plaintext-only') e.setAttribute('contenteditable', 'true');
    e.setAttribute('data-dh-edit', '');
  }
  d.addEventListener('input', onEditInput, true);
  d.addEventListener('click', onEditClick, true);
  refreshTools();
}
function onEditInput(e) { const el = e.target.closest?.('[data-dh-edit]'); if (el) edited.add(el); }
function onEditClick(e) {
  if (!editing) return;
  const t = e.target.closest?.('text,tspan'); if (!t || !t.closest('svg')) return;
  const target = t.tagName.toLowerCase() === 'tspan' || !t.querySelector('tspan') ? t : t.querySelector('tspan');
  const v = window.prompt(T('editPrompt'), target.textContent);
  if (v != null && v !== target.textContent) { target.textContent = v; edited.add(target); }
}
function stopEdit(save) {
  const d = frame.contentDocument;
  d.removeEventListener('input', onEditInput, true); d.removeEventListener('click', onEditClick, true);
  editing = false;
  if (!save || !edited.size) { rebuild(current); return; }
  const slides = liveSlides(), srcs = new Map();
  for (const el of edited) {
    const s = el.closest('.slide'), i = slides.indexOf(s); if (i < 0) continue;
    if (!srcs.has(i)) srcs.set(i, parseSlide(i));
    const d2 = [...srcs.get(i).querySelectorAll('*')][indexIn(s, el)]; if (!d2) continue;
    const tmp = el.cloneNode(true);
    tmp.querySelectorAll('script,style,iframe,object,embed').forEach(x => x.remove());
    [tmp, ...tmp.querySelectorAll('*')].forEach(x => [...x.attributes].forEach(a => { if (/^on|^contenteditable$|^data-dh-edit$/i.test(a.name)) x.removeAttribute(a.name); }));
    d2.innerHTML = tmp.innerHTML;
    // an edited number must stay as typed: drop its count-up
    [d2, ...d2.querySelectorAll('[data-to]')].forEach(x => { ['data-to', 'data-final', 'data-dec', 'data-pre', 'data-suf', 'data-sign'].forEach(a => x.removeAttribute(a)); });
    const counter = d2.closest('[data-to]'); if (counter) counter.removeAttribute('data-to');
  }
  for (const [i, src] of srcs) deck.slides[i] = src.outerHTML;
  notesState = notesState.filter(n => n[1] !== 'edited').concat([['fix', 'edited', { n: edited.size }]]);
  rebuild(current);
}

// 3. slide order
function moveSlide(i, by) {
  const j = i + by; if (j < 0 || j >= deck.slides.length) return;
  [deck.slides[i], deck.slides[j]] = [deck.slides[j], deck.slides[i]];
  rebuild(j);
}
function deleteSlide(i) {
  if (deck.slides.length < 2 || !window.confirm(T('confirmDel', { i: i + 1 }))) return;
  deck.slides.splice(i, 1);
  rebuild(Math.min(i, deck.slides.length - 1));
}

// 4. exports
const saveBlob = (blob, name) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 30000); };
const baseName = () => (deck.title || 'presentation').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60) || 'presentation';
// PDF: one 16:9 page per slide, built here from the rendered slides (no print dialog, nothing cut);
// if the browser cannot render slides to images (Safari), fall back to its print dialog
function printPdf() {
  const f = document.createElement('iframe');
  f.style.cssText = 'position:fixed;left:-20000px;top:0;width:1600px;height:900px;border:0';
  f.onload = () => setTimeout(() => { try { f.contentWindow.focus(); f.contentWindow.print(); } finally { setTimeout(() => f.remove(), 120000); } }, 400);
  document.body.appendChild(f);
  f.srcdoc = built;
  notesState = notesState.filter(n => n[1] !== 'pdfHelp').concat([['fix', 'pdfHelp']]); render();
}
async function buildPdf(imgs) {
  const enc = new TextEncoder(), chunks = [], offsets = [];
  let len = 0;
  const put = x => { const u = typeof x === 'string' ? enc.encode(x) : x; chunks.push(u); len += u.length; };
  const obj = (n, body) => { offsets[n] = len; put(`${n} 0 obj\n`); body(); put('\nendobj\n'); };
  // text strings in UTF-16BE so accents survive in the document title
  const utf16 = str => '<FEFF' + [...str].map(c => { const cp = c.codePointAt(0); const u = cp > 0xFFFF ? [0xD800 + ((cp - 0x10000) >> 10), 0xDC00 + ((cp - 0x10000) & 0x3FF)] : [cp]; return u.map(v => v.toString(16).padStart(4, '0')).join(''); }).join('').toUpperCase() + '>';
  const W = 960, H = 540, n = imgs.length, first = 4;
  put('%PDF-1.4\n'); put(new Uint8Array([0x25, 0xE2, 0xE3, 0xCF, 0xD3, 0x0A]));
  obj(1, () => put('<< /Type /Catalog /Pages 2 0 R >>'));
  obj(2, () => put(`<< /Type /Pages /Count ${n} /Kids [${imgs.map((_, k) => `${first + 3 * k} 0 R`).join(' ')}] >>`));
  obj(3, () => put(`<< /Title ${utf16(deck.title || '')} /Creator (DeckHTML Studio) /Producer (DeckHTML Studio) >>`));
  for (let k = 0; k < n; k++) {
    const pg = first + 3 * k, content = `q ${W} 0 0 ${H} 0 0 cm /Im0 Do Q`;
    const jpg = new Uint8Array(await imgs[k].blob.arrayBuffer());
    obj(pg, () => put(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${H}] /Resources << /XObject << /Im0 ${pg + 2} 0 R >> >> /Contents ${pg + 1} 0 R >>`));
    obj(pg + 1, () => { put(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`); });
    obj(pg + 2, () => { put(`<< /Type /XObject /Subtype /Image /Width ${imgs[k].w} /Height ${imgs[k].h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length} >>\nstream\n`); put(jpg); put('\nendstream'); });
  }
  const total = first + 3 * n, xref = len;
  put(`xref\n0 ${total}\n0000000000 65535 f \n` + offsets.slice(1).map(o => String(o).padStart(10, '0') + ' 00000 n \n').join(''));
  put(`trailer\n<< /Size ${total} /Root 1 0 R /Info 3 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
  return new Blob(chunks, { type: 'application/pdf' });
}
async function exportPdf() {
  const btn = $('x-pdf'), label = btn.textContent;
  btn.disabled = true;
  try {
    const imgs = await renderSlides(1.5, (i, n) => { btn.textContent = T('exporting', { i, n }); }, 'image/jpeg');
    imgs.forEach(im => { im.w = 2400; im.h = 1350; });
    saveBlob(await buildPdf(imgs), baseName() + '.pdf');
    notesState = notesState.filter(x => x[1] !== 'pdfHelp');
  } catch (e) {
    printPdf();
  }
  btn.textContent = label; btn.disabled = false; render();
}
// a slide is drawn into a canvas through an SVG <foreignObject>: works in Chromium and Firefox; Safari blocks reading it back
async function renderSlides(scale = 1.5, onStep = () => {}, type = 'image/png') {
  const w = frame.contentWindow, d = frame.contentDocument;
  const css = [...d.querySelectorAll('style')].filter(s => s.id !== 'dh-edit').map(s => s.textContent).join('\n')
    + '\n.slide{visibility:visible!important;opacity:1!important;transform:none!important;transition:none!important}';
  const out = [], slides = liveSlides();
  for (let i = 0; i < slides.length; i++) {
    onStep(i + 1, slides.length);
    w.DeckHTML.show(i); w.DeckHTML.finish();
    const wrap = d.createElementNS('http://www.w3.org/1999/xhtml', 'div');
    wrap.setAttribute('class', d.body.className);
    wrap.setAttribute('style', 'position:relative;width:1600px;height:900px;overflow:hidden;font-family:var(--font);-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility');
    const st = d.createElementNS('http://www.w3.org/1999/xhtml', 'style'); st.textContent = css; wrap.appendChild(st);
    const c = slides[i].cloneNode(true);
    c.classList.remove('past'); [...c.classList].filter(x => x.startsWith('tr-')).forEach(x => c.classList.remove(x)); c.classList.add('active');
    c.removeAttribute('inert'); c.removeAttribute('aria-hidden');
    c.querySelectorAll('.speaker-notes,[data-dh-edit]').forEach(x => { if (x.classList.contains('speaker-notes')) x.remove(); else { x.removeAttribute('contenteditable'); x.removeAttribute('data-dh-edit'); } });
    wrap.appendChild(c);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900"><foreignObject x="0" y="0" width="1600" height="900">${new XMLSerializer().serializeToString(wrap)}</foreignObject></svg>`;
    const img = new Image();
    await new Promise((ok, ko) => { img.onload = ok; img.onerror = () => ko(new Error('render')); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); });
    const cv = document.createElement('canvas'); cv.width = 1600 * scale; cv.height = 900 * scale;
    const g = cv.getContext('2d'); g.scale(scale, scale); g.drawImage(img, 0, 0, 1600, 900);
    const blob = await new Promise((ok, ko) => { try { cv.toBlob(b => (b ? ok(b) : ko(new Error('blob'))), type, 0.92); } catch (e) { ko(e); } });
    out.push({ blob, notes: (deck.slides[i].match(/<aside class="speaker-notes">([\s\S]*?)<\/aside>/) || [, ''])[1], label: slides[i].getAttribute('aria-label') || '' });
  }
  show(current);
  return out;
}
// minimal ZIP writer (stored entries, UTF-8 names) for the PNG bundle and the .pptx package
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc32 = u => { let c = 0xFFFFFFFF; for (let i = 0; i < u.length; i++) c = CRC[(c ^ u[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
async function zip(files) {
  const enc = new TextEncoder(), parts = [], central = []; let off = 0;
  const now = new Date(), dt = ((now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1)) & 0xFFFF,
    dd = (((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate()) & 0xFFFF;
  for (const [name, data] of files) {
    const u = data instanceof Blob ? new Uint8Array(await data.arrayBuffer()) : typeof data === 'string' ? enc.encode(data) : data;
    const n = enc.encode(name), crc = crc32(u), h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
    h.setUint16(10, dt, true); h.setUint16(12, dd, true); h.setUint32(14, crc, true); h.setUint32(18, u.length, true); h.setUint32(22, u.length, true);
    h.setUint16(26, n.length, true); h.setUint16(28, 0, true);
    parts.push(new Uint8Array(h.buffer), n, u);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
    c.setUint16(12, dt, true); c.setUint16(14, dd, true); c.setUint32(16, crc, true); c.setUint32(20, u.length, true); c.setUint32(24, u.length, true);
    c.setUint16(28, n.length, true); c.setUint32(42, off, true);
    central.push(new Uint8Array(c.buffer), n);
    off += 30 + n.length + u.length;
  }
  const size = central.reduce((s, x) => s + x.length, 0), e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, size, true); e.setUint32(16, off, true);
  return new Blob([...parts, ...central, new Uint8Array(e.buffer)]);
}
const xml = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const plainNotes = html => { const d = document.createElement('div'); d.innerHTML = html; return d.textContent.trim(); };
async function buildPptx(imgs) {
  const H = PPTX.head, R = PPTX.rel, files = Object.entries(PPTX.parts);
  const rels = items => H + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + items.map(([i, t, g]) => `<Relationship Id="${i}" Type="${t.startsWith('http') ? t : R + '/' + t}" Target="${g}"/>`).join('') + '</Relationships>';
  const n = imgs.length, ct = ['<Default Extension="png" ContentType="image/png"/>', '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', '<Default Extension="xml" ContentType="application/xml"/>'];
  const ov = (p, t) => ct.push(`<Override PartName="/${p}" ContentType="application/vnd.openxmlformats-officedocument.${t}"/>`);
  ov('ppt/presentation.xml', 'presentationml.presentation.main+xml'); ov('ppt/slideMasters/slideMaster1.xml', 'presentationml.slideMaster+xml');
  ov('ppt/slideLayouts/slideLayout1.xml', 'presentationml.slideLayout+xml'); ov('ppt/theme/theme1.xml', 'theme+xml'); ov('ppt/theme/theme2.xml', 'theme+xml');
  ov('ppt/notesMasters/notesMaster1.xml', 'presentationml.notesMaster+xml'); ov('ppt/presProps.xml', 'presentationml.presProps+xml');
  ov('ppt/viewProps.xml', 'presentationml.viewProps+xml'); ov('ppt/tableStyles.xml', 'presentationml.tableStyles+xml');
  ov('docProps/app.xml', 'extended-properties+xml');
  ct.push('<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>');
  const presRels = [['rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'], ['rId2', 'presProps', 'presProps.xml'], ['rId3', 'viewProps', 'viewProps.xml'],
    ['rId4', 'theme', 'theme/theme1.xml'], ['rId5', 'tableStyles', 'tableStyles.xml'], ['rIdNM', 'notesMaster', 'notesMasters/notesMaster1.xml']];
  let ids = '';
  imgs.forEach((im, k) => {
    const i = k + 1;
    ov(`ppt/slides/slide${i}.xml`, 'presentationml.slide+xml'); ov(`ppt/notesSlides/notesSlide${i}.xml`, 'presentationml.notesSlide+xml');
    presRels.push([`rId${100 + i}`, 'slide', `slides/slide${i}.xml`]);
    ids += `<p:sldId id="${255 + i}" r:id="rId${100 + i}"/>`;
    files.push([`ppt/slides/slide${i}.xml`, PPTX.slide.replace('%%NAME%%', `Slide ${i}`).replace('%%DESCR%%', xml(im.label))]);
    files.push([`ppt/slides/_rels/slide${i}.xml.rels`, rels([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'image', `../media/image${i}.png`], ['rId3', 'notesSlide', `../notesSlides/notesSlide${i}.xml`]])]);
    files.push([`ppt/media/image${i}.png`, im.blob]);
    const paras = plainNotes(im.notes).split(/\n+/).filter(Boolean).map(l => `<a:p><a:r><a:rPr lang="${xml(document.documentElement.lang)}" dirty="0"/><a:t>${xml(l)}</a:t></a:r></a:p>`).join('') || '<a:p><a:endParaRPr lang="fr-FR"/></a:p>';
    files.push([`ppt/notesSlides/notesSlide${i}.xml`, PPTX.notes.replace('%%PARAS%%', paras)]);
    files.push([`ppt/notesSlides/_rels/notesSlide${i}.xml.rels`, rels([['rId1', 'notesMaster', '../notesMasters/notesMaster1.xml'], ['rId2', 'slide', `../slides/slide${i}.xml`]])]);
  });
  files.push(['ppt/presentation.xml', PPTX.parts['ppt/presentation.xml'].replace('%%SLDIDS%%', ids)]);
  files.splice(files.findIndex(f => f[0] === 'ppt/presentation.xml'), 1);
  files.push(['ppt/_rels/presentation.xml.rels', rels(presRels)]);
  files.push(['_rels/.rels', rels([['rId1', 'officeDocument', 'ppt/presentation.xml'], ['rId2', 'http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties', 'docProps/core.xml'], ['rId3', 'extended-properties', 'docProps/app.xml']])]);
  const iso = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
  files.push(['docProps/core.xml', H + `<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>${xml(deck.title || '')}</dc:title><dc:creator>DeckHTML Studio</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">${iso}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">${iso}</dcterms:modified></cp:coreProperties>`]);
  files.push(['docProps/app.xml', H + `<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>DeckHTML Studio</Application><Slides>${n}</Slides><Notes>${n}</Notes></Properties>`]);
  files.unshift(['[Content_Types].xml', H + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + ct.join('') + '</Types>']);
  return zip(files);
}
async function exportImages(kind) {
  const btn = $(kind === 'pptx' ? 'x-pptx' : 'x-png'), label = btn.textContent;
  btn.disabled = true;
  try {
    const imgs = await renderSlides(1.5, (i, n) => { btn.textContent = T('exporting', { i, n }); });
    if (kind === 'pptx') {
      saveBlob(await buildPptx(imgs), baseName() + '.pptx');
      notesState = notesState.filter(x => x[1] !== 'pptxNote').concat([['fix', 'pptxNote']]);
    } else saveBlob(await zip(imgs.map((im, k) => [`${baseName()}-${String(k + 1).padStart(2, '0')}.png`, im.blob])), baseName() + '-images.zip');
  } catch (e) {
    notesState = notesState.filter(x => x[1] !== 'pngUnsupported').concat([['bad', 'pngUnsupported']]);
  }
  btn.textContent = label; btn.disabled = false; render();
}
$('autofix').onclick = autoFix;
$('edit').onclick = () => (editing ? stopEdit(true) : startEdit());
$('edit-cancel').onclick = () => stopEdit(false);
$('x-pdf').onclick = exportPdf;
$('x-png').onclick = () => exportImages('png');
$('x-pptx').onclick = () => exportImages('pptx');
$('slides').addEventListener('click', e => {
  const b = e.target.closest('button[data-act]'); if (!b) return;
  e.stopPropagation();
  const i = Number(b.dataset.i);
  if (b.dataset.act === 'up') moveSlide(i, -1); else if (b.dataset.act === 'down') moveSlide(i, 1); else deleteSlide(i);
});
