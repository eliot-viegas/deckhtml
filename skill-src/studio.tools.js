// ---------------------------------------------------------------- Studio tools: auto-fix, editing, slide order, exports
const PPTX = %%PPTX%%;
const liveSlides = () => [...frame.contentDocument.querySelectorAll('#stage > .slide')];
const parseSlide = i => new DOMParser().parseFromString('<!doctype html><body>' + deck.slides[i], 'text/html').body.firstElementChild;
const indexIn = (slide, el) => [...slide.querySelectorAll('*')].indexOf(el);
const rgbOf = c => { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return null; const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
const toColor = o => new DeckTheme.Color(o.r / 255, o.g / 255, o.b / 255);

function refreshTools() {
  const ready = !!deck && !busy && results.length > 0;
  ['edit', 'x-pdf', 'x-pptx'].forEach(id => { $(id).disabled = !ready; });
  $('edit').textContent = T(editing ? 'save' : 'edit');
  $('edit-cancel').hidden = !editing;
  $('edit-help').hidden = !editing;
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
  // paper-safe print: whatever the paper size, each slide is scaled to fit a landscape A4/Letter page
  f.srcdoc = built.replace('</head>', '<style>@media print{@page{size:landscape;margin:0}html,body{width:auto!important;background:#fff!important}'
    + '.stage{width:auto!important}.slide{zoom:.46;break-inside:avoid;page-break-inside:avoid;margin:0 auto 24px}}</style></head>');
  notesState = notesState.filter(n => n[1] !== 'pdfHelp').concat([['fix', 'pdfHelp']]); render();
}
async function buildPdf(imgs, W = 960, H = 540) {
  const enc = new TextEncoder(), chunks = [], offsets = [];
  let len = 0;
  const put = x => { const u = typeof x === 'string' ? enc.encode(x) : x; chunks.push(u); len += u.length; };
  const obj = (n, body) => { offsets[n] = len; put(`${n} 0 obj\n`); body(); put('\nendobj\n'); };
  // text strings in UTF-16BE so accents survive in the document title
  const utf16 = str => '<FEFF' + [...str].map(c => { const cp = c.codePointAt(0); const u = cp > 0xFFFF ? [0xD800 + ((cp - 0x10000) >> 10), 0xDC00 + ((cp - 0x10000) & 0x3FF)] : [cp]; return u.map(v => v.toString(16).padStart(4, '0')).join(''); }).join('').toUpperCase() + '>';
  const n = imgs.length, first = 4;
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
// draws an element (with its own <style>) into an image through an SVG <foreignObject>; checks the browser really painted it
async function rasterize(wrap, W, H, scale, bg, type) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><foreignObject x="0" y="0" width="${W}" height="${H}">${new XMLSerializer().serializeToString(wrap)}</foreignObject></svg>`;
  const img = new Image();
  await new Promise((ok, ko) => { img.onload = ok; img.onerror = () => ko(new Error('render')); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); });
  try { await img.decode(); } catch (_) {}
  const cv = document.createElement('canvas'); cv.width = W * scale; cv.height = H * scale;
  const g = cv.getContext('2d'); g.scale(scale, scale);
  const painted = () => {
    const t = document.createElement('canvas'); t.width = 64; t.height = Math.round(64 * H / W);
    const x = t.getContext('2d'); x.drawImage(cv, 0, 0, t.width, t.height);
    const d = x.getImageData(0, 0, t.width, t.height).data; let lo = Infinity, hi = -Infinity, clear = 0;
    for (let k = 0; k < d.length; k += 4) { if (d[k + 3] < 250) clear++; const v = d[k] + d[k + 1] + d[k + 2]; lo = Math.min(lo, v); hi = Math.max(hi, v); }
    return clear < 64 && hi - lo > 40;
  };
  let ok = false;
  for (const wait of [0, 250, 700]) {
    if (wait) await new Promise(r => setTimeout(r, wait));
    g.fillStyle = bg && !/rgba\(0, 0, 0, 0\)|transparent/.test(bg) ? bg : '#ffffff';
    g.fillRect(0, 0, W, H); g.drawImage(img, 0, 0, W, H);
    if ((ok = painted())) break;
  }
  if (!ok) throw new Error('blank');
  return new Promise((res, ko) => { try { cv.toBlob(b => (b ? res(b) : ko(new Error('blob'))), type, 0.92); } catch (e) { ko(e); } });
}
async function renderSlides(scale = 1.5, onStep = () => {}, type = 'image/png') {
  const w = frame.contentWindow, d = frame.contentDocument;
  const css = [...d.querySelectorAll('style')].filter(s => s.id !== 'dh-edit').map(s => s.textContent).join('\n')
    + '\n.slide{visibility:visible!important;opacity:1!important;transform:none!important;transition:none!important}';
  // theme variables written on the wrapper itself: some engines (Safari) do not carry :root variables into the drawn image
  const vars = [...css.matchAll(/:root\s*\{([^}]*)\}/g)].map(m => m[1].trim().replace(/;$/, '')).filter(Boolean).join(';');
  const out = [], slides = liveSlides();
  for (let i = 0; i < slides.length; i++) {
    onStep(i + 1, slides.length);
    w.DeckHTML.show(i); w.DeckHTML.finish();
    const wrap = d.createElementNS('http://www.w3.org/1999/xhtml', 'div');
    wrap.setAttribute('class', d.body.className);
    const bg = w.getComputedStyle(slides[i]).backgroundColor;
    wrap.setAttribute('style', vars + ';position:relative;width:1600px;height:900px;overflow:hidden;font-family:var(--font);'
      + `background:${bg};-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility`);
    const st = d.createElementNS('http://www.w3.org/1999/xhtml', 'style'); st.textContent = css; wrap.appendChild(st);
    const c = slides[i].cloneNode(true);
    c.style.background = bg;
    c.classList.remove('past'); [...c.classList].filter(x => x.startsWith('tr-')).forEach(x => c.classList.remove(x)); c.classList.add('active');
    c.removeAttribute('inert'); c.removeAttribute('aria-hidden');
    c.querySelectorAll('.speaker-notes,[data-dh-edit]').forEach(x => { if (x.classList.contains('speaker-notes')) x.remove(); else { x.removeAttribute('contenteditable'); x.removeAttribute('data-dh-edit'); } });
    wrap.appendChild(c);
    const blob = await rasterize(wrap, 1600, 900, scale, bg, type);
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
  const btn = $('x-pptx'), label = btn.textContent;
  btn.disabled = true;
  try {
    const imgs = await renderSlides(1.5, (i, n) => { btn.textContent = T('exporting', { i, n }); });
    saveBlob(await buildPptx(imgs), baseName() + '.pptx');
    notesState = notesState.filter(x => x[1] !== 'pptxNote').concat([['fix', 'pptxNote']]);
  } catch (e) {
    notesState = notesState.filter(x => x[1] !== 'pngUnsupported').concat([['bad', 'pngUnsupported']]);
  }
  btn.textContent = label; btn.disabled = false; render();
}
$('edit').onclick = () => (editing ? stopEdit(true) : startEdit());
$('edit-cancel').onclick = () => stopEdit(false);
$('x-pdf').onclick = exportPdf;
$('x-pptx').onclick = () => exportImages('pptx');
$('slides').addEventListener('click', e => {
  const b = e.target.closest('button[data-act]'); if (!b) return;
  e.stopPropagation();
  const i = Number(b.dataset.i);
  if (b.dataset.act === 'up') moveSlide(i, -1); else if (b.dataset.act === 'down') moveSlide(i, 1); else deleteSlide(i);
});

// 5. several presenters: names -> message for the AI; once a deck is loaded, who presents which slides, a script, names in the notes
const notesOf = i => { const m = /<aside class="speaker-notes">([\s\S]*?)<\/aside>/.exec(deck.slides[i]); const t = m ? plainNotes(m[1]) : ''; return t === '—' ? '' : t; };
const titleOf = i => { const m = /aria-label="([^"]*)"/.exec(deck.slides[i]); return m ? plainNotes(m[1]) : ''; };
const words = t => (t.match(/[\p{L}\p{N}’'-]+/gu) || []).length;
const escRe = x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
function speakerPlan() {
  if (!deck || !speakers.length) return null;
  const n = deck.slides.length, notes = [...Array(n)].map((_, i) => notesOf(i)), w = notes.map(t => Math.max(1, words(t)));
  // the AI's own split: notes that start with one of the names ("Léa — …", "Léa : …")
  const who = notes.map(t => speakers.find(s => new RegExp('^\\s*' + escRe(s) + '\\s*[—–:-]', 'iu').test(t)) || null);
  let found = who.filter(Boolean).length >= Math.ceil(n * 0.6), owner;
  if (found) {
    owner = who.slice();
    for (let i = 0; i < n; i++) if (!owner[i]) owner[i] = owner[i - 1] || owner.find(Boolean);
  } else {
    // balanced contiguous blocks by spoken length; every presenter gets at least one slide when possible
    const total = w.reduce((a, b) => a + b, 0), k = Math.min(speakers.length, n);
    owner = []; let acc = 0, p = 0;
    for (let i = 0; i < n; i++) {
      const left = n - i, need = k - p - 1;
      if (p < k - 1 && i > 0 && (acc >= total * (p + 1) / k - w[i] / 2 || left <= need)) p++;
      owner.push(speakers[p]); acc += w[i];
    }
  }
  const rate = /^(fr|es|it|pt)/.test(document.documentElement.lang) ? 140 : 130;  // spoken words per minute
  const plan = speakers.map(s => ({ name: s, slides: owner.map((o, i) => (o === s ? i : -1)).filter(i => i >= 0) }));
  plan.forEach(p => { p.words = p.slides.reduce((a, i) => a + words(notes[i]), 0); p.min = p.words ? Math.max(0.5, Math.round(p.words / rate * 2) / 2) : 0; });
  return { plan, owner, notes, found };
}
const ranges = list => { const out = []; for (const i of list) { const r = out[out.length - 1]; if (r && i === r[1] + 1) r[1] = i; else out.push([i, i]); } return out; };
function renderSpeakers() {
  $('sp-chips').innerHTML = speakers.map(s => `<span>${esc(s)}<button type="button" data-sp="${esc(s)}" aria-label="${esc(T('spRemove', { c: s }))}" title="${esc(T('spRemove', { c: s }))}">×</button></span>`).join('');
  const box = $('sp-plan');
  if (!speakers.length) { box.innerHTML = ''; return; }
  const sp = speakerPlan();
  if (!sp) { box.innerHTML = `<p class="help">${esc(T('spEmpty'))}</p>`; return; }
  box.innerHTML = '<ul>' + sp.plan.map(p => `<li><b>${esc(p.name)}</b>${p.slides.length ? ranges(p.slides).map(([a, b]) => esc(a === b ? T('spOne', { a: a + 1 }) : T('spRange', { a: a + 1, b: b + 1 }))).join(', ') : esc(T('spNone'))}`
      + (p.min ? ` · ${esc(T('spTime', { m: String(p.min).replace('.', I18N[UI].dec) }))}` : '') + '</li>').join('') + '</ul>'
    + `<p class="help">${esc(T(sp.found ? 'spFound' : 'spSplit'))}</p>`
    + `<div class="row" style="margin-top:8px"><button class="ghost" id="sp-dl" type="button">${esc(T('spDownload'))}</button>`
    + (sp.found ? '' : `<button class="ghost" id="sp-write" type="button">${esc(T('spWrite'))}</button>`) + '</div>';
  $('sp-dl').onclick = exportScript;
  if ($('sp-write')) $('sp-write').onclick = writeNames;
}
function scriptText() {
  const sp = speakerPlan(); if (!sp) return '';
  const lines = [`${T('spScript')} — ${deck.title || ''}`, ''];
  for (const p of sp.plan) {
    lines.push(`== ${p.name} — ${p.slides.length ? ranges(p.slides).map(([a, b]) => (a === b ? T('spOne', { a: a + 1 }) : T('spRange', { a: a + 1, b: b + 1 }))).join(', ') : T('spNone')}${p.min ? ' · ' + T('spTime', { m: String(p.min).replace('.', I18N[UI].dec) }) : ''}`, '');
    for (const i of p.slides) {
      const t = sp.notes[i].replace(new RegExp('^\\s*' + escRe(p.name) + '\\s*[—–:-]\\s*', 'iu'), '');
      lines.push(`[${i + 1}] ${titleOf(i)}`, t || T('spNoNotes'), '');
    }
  }
  return lines.join('\n');
}
function writeNames() {
  const sp = speakerPlan(); if (!sp) return;
  sp.owner.forEach((name, i) => {
    const s = parseSlide(i);
    let a = s.querySelector('.speaker-notes');
    if (!a) { a = s.ownerDocument.createElement('aside'); a.className = 'speaker-notes'; s.appendChild(a); }
    const t = a.textContent.trim() === '—' ? '' : a.textContent.trim();
    if (!new RegExp('^\\s*' + escRe(name) + '\\s*[—–:-]', 'iu').test(t)) a.textContent = `${name} — ${t}`.trim();
    deck.slides[i] = s.outerHTML;
  });
  notesState = notesState.filter(n => n[1] !== 'spWritten').concat([['fix', 'spWritten']]);
  rebuild(current);
}
const addSpeaker = () => {
  const v = $('sp-name').value.split(/[,;\n]/).map(x => x.trim()).filter(Boolean);
  for (const x of v) if (!speakers.some(s => s.toLowerCase() === x.toLowerCase()) && speakers.length < 12) speakers.push(x.slice(0, 40));
  $('sp-name').value = ''; renderSpeakers(); prompt();
};
$('sp-add').onclick = addSpeaker;
$('sp-name').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); addSpeaker(); } });
$('sp-min').addEventListener('input', () => prompt());
$('sp-chips').addEventListener('click', e => { const b = e.target.closest('button[data-sp]'); if (!b) return; speakers = speakers.filter(s => s !== b.dataset.sp); renderSpeakers(); prompt(); });
renderSpeakers();

// the script as a document: one A4 page (or more) per presenter, in the deck's colours, like a printed rehearsal script
function scriptPages() {
  const sp = speakerPlan(); if (!sp) return null;
  const dl = (frame.contentDocument.documentElement.lang || UI).slice(0, 2).toLowerCase(), D = I18N[dl] || I18N[UI];
  const TL = (k, v = {}) => String(D[k] ?? I18N.en[k]).replace(/\{(\w+)\}/g, (_, x) => v[x] ?? '');
  const root = frame.contentWindow.getComputedStyle(frame.contentDocument.documentElement);
  const cv = k => root.getPropertyValue(k).trim();
  const bars = [cv('--text') || '#111111', cv('--accent') || '#d7263d'];
  const body = cv('--font') || 'system-ui, sans-serif';
  const cond = '"Oswald", "Barlow Condensed", "Avenir Next Condensed", "Roboto Condensed", "Arial Narrow", "Helvetica Neue", Arial, sans-serif';
  const css = `.scr{box-sizing:border-box;width:794px;height:1123px;padding:58px 64px;background:#fff;color:#1c1c1c;font-family:${body};-webkit-font-smoothing:antialiased}
.scr *{box-sizing:border-box}.scr h1{display:flex;align-items:center;gap:14px;margin:0;font-family:${cond};font-stretch:condensed;font-weight:700;font-size:40px;line-height:1;letter-spacing:-.01em}
.scr h1 i{display:inline-block;width:7px;height:38px}.scr h1 small{font-size:20px;font-weight:500;color:#8a8a8a;margin-left:6px}
.scr .meta{font-size:11.5px;line-height:1.4;color:#7c7c7c;margin:10px 0 6px;padding-bottom:16px;border-bottom:1px solid #dcdcdc}
.scr .row{display:grid;grid-template-columns:86px 1fr;column-gap:14px;padding:14px 0 12px;border-bottom:1px solid #e4e4e4}
.scr .n{font-family:${cond};font-stretch:condensed;font-weight:600;font-size:12.5px;color:#8a8a8a;padding-top:3px}
.scr h2{margin:0 0 8px;font-family:${cond};font-stretch:condensed;font-weight:600;font-size:16px;line-height:1.25}
.scr p{margin:0 0 5px;font-size:11.6px;line-height:1.62;color:#2b2b2b}.scr p.none{color:#9a9a9a;font-style:italic}`;
  const host = document.createElement('div');
  host.style.cssText = 'position:fixed;left:-20000px;top:0';
  const st = document.createElement('style'); st.textContent = css; host.appendChild(st);
  document.body.appendChild(host);
  const pages = [], fmt = m => String(Math.round(m * 10) / 10).replace('.', D.dec);
  const rate = /^(fr|es|it|pt)/.test(dl) ? 140 : 130;
  sp.plan.forEach((p, k) => {
    const secs = [...new Set(p.slides.map(i => (/data-section="([^"]*)"/.exec(deck.slides[i]) || [, ''])[1]).filter(Boolean).map(plainNotes))];
    const range = p.slides.length ? ranges(p.slides).map(([a, b]) => (a === b ? TL('scrSlide', { a: a + 1 }) : TL('scrSlides', { a: a + 1, b: b + 1 }))).join(', ') : TL('spNone');
    const meta = [range, p.words ? TL('scrAbout', { m: fmt(p.words / rate) }) : '', secs.join(', ')].filter(Boolean).join(' · ');
    const newPage = cont => {
      const pg = document.createElement('div'); pg.className = 'scr';
      pg.innerHTML = `<h1><i style="background:${bars[k % 2]}"></i>${esc(p.name)}${cont ? `<small>(${esc(TL('scrCont'))})</small>` : ''}</h1>` + (cont ? '' : `<div class="meta">${esc(meta)}</div>`);
      const box = document.createElement('div'); pg.appendChild(box); host.appendChild(pg); pages.push(pg); return box;
    };
    let box = newPage(false);
    // the page has a fixed A4 height: compare where the content ends with the bottom margin
    const full = () => box.getBoundingClientRect().bottom - box.parentElement.getBoundingClientRect().top > 1123 - 58;
    for (const i of p.slides) {
      const text = sp.notes[i].replace(new RegExp('^\\s*' + escRe(p.name) + '\\s*[—–:-]\\s*', 'iu'), '');
      const row = document.createElement('div'); row.className = 'row';
      row.innerHTML = `<div class="n">${esc(TL('scrShort', { n: i + 1 }))}</div><div><h2>${esc(titleOf(i))}</h2>`
        + (text ? text.split(/\n+/).map(t => `<p>${esc(t)}</p>`).join('') : `<p class="none">${esc(T('spNoNotes'))}</p>`) + '</div>';
      box.appendChild(row);
      if (full() && box.children.length > 1) { row.remove(); box = newPage(true); box.appendChild(row); }
    }
  });
  return { host, pages, css, name: TL('scrFile') };
}
async function exportScript() {
  const btn = $('sp-dl'), label = btn.textContent, sp = scriptPages(); if (!sp) return;
  btn.disabled = true;
  try {
    const imgs = [];
    for (let i = 0; i < sp.pages.length; i++) {
      btn.textContent = T('exporting', { i: i + 1, n: sp.pages.length });
      const wrap = document.createElementNS('http://www.w3.org/1999/xhtml', 'div');
      const st = document.createElementNS('http://www.w3.org/1999/xhtml', 'style'); st.textContent = sp.css; wrap.appendChild(st);
      wrap.appendChild(sp.pages[i].cloneNode(true));
      imgs.push({ blob: await rasterize(wrap, 794, 1123, 2, '#ffffff', 'image/jpeg'), w: 1588, h: 2246 });
    }
    saveBlob(await buildPdf(imgs, 595.28, 841.89), baseName() + '-' + sp.name + '.pdf');
  } catch (e) {
    // the browser could not draw the pages: print them instead (A4 portrait, one presenter per page)
    const f = document.createElement('iframe');
    f.style.cssText = 'position:fixed;left:-20000px;top:0;width:794px;height:1123px;border:0';
    f.onload = () => setTimeout(() => { try { f.contentWindow.focus(); f.contentWindow.print(); } finally { setTimeout(() => f.remove(), 120000); } }, 300);
    document.body.appendChild(f);
    f.srcdoc = `<!doctype html><html><head><meta charset="utf-8"><title>${esc(deck.title || '')}</title><style>@page{size:A4;margin:0}body{margin:0}${sp.css}.scr{page-break-after:always;break-after:page}</style></head><body>${sp.pages.map(pg => pg.outerHTML).join('')}</body></html>`;
    notesState = notesState.filter(n => n[1] !== 'pdfHelp').concat([['fix', 'pdfHelp']]); render();
  } finally {
    sp.host.remove(); btn.textContent = label; btn.disabled = false;
  }
}

