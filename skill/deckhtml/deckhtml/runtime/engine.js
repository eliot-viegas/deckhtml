/* DeckHTML runtime v3 — navigation, motion and presenter tools. No dependencies, no network. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const stage = $('stage');
  const slides = stage ? [...stage.querySelectorAll(':scope > .slide')] : [];
  if (!slides.length) return;
  const root = document.documentElement;
  const params = new URLSearchParams(location.search);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const motionOn = () => !reduce.matches && params.get('motion') !== '0';
  root.classList.add('js');
  root.classList.toggle('motion', motionOn());
  reduce.addEventListener?.('change', () => root.classList.toggle('motion', motionOn()));
  let index = 0, modal = null, returnFocus = null, touch = null, statusTimer, idleTimer;
  const raf = new Set();
  const controls = $('controls'), recover = $('recover');
  const label = s => s.getAttribute('aria-label') || s.querySelector('h1,h2')?.textContent || 'Slide';

  /* Densify: a short list, card row, table or text block that leaves a large empty band in its cell is
     set in a larger type scale (--fz, class .dense) until it fills ~85 % of the cell, then stretched to the
     cell (class .fill). Reverted step by step if anything overflows. Dark/accent cards are never stretched.
     Opt out per slide with data-fill="off". Measured once at load, without motion. */
  const STRETCH = ':scope > .viz > :is(.cards,.points,.tbl-wrap,.text)';
  const over = el => el.scrollHeight > el.clientHeight + 2 || el.scrollWidth > el.clientWidth + 2;
  function densify(s) {
    const body = s.querySelector('.s-main > .s-body');
    if (!body || s.dataset.fill === 'off') return;
    for (const blk of body.querySelectorAll(':scope > .blk')) {
      // a lone card (often a dark side panel) hugs its content instead of becoming a tall empty box
      if (blk.matches('.card') || !blk.querySelector(STRETCH) || blk.querySelectorAll(':scope > .viz > .cards > .card').length === 1) continue;
      const keep = blk.style.alignSelf;
      blk.style.alignSelf = 'stretch';
      const H = blk.getBoundingClientRect().height;
      blk.style.alignSelf = 'start';
      const used = () => {
        let top = Infinity, bot = -Infinity;
        for (const e of blk.querySelectorAll(':scope > .viz > *, :scope > .blk-h')) {
          const r = e.getBoundingClientRect();
          if (r.height) { top = Math.min(top, r.top); bot = Math.max(bot, r.bottom); }
        }
        return bot > top ? (bot - top) / H : 1;
      };
      const broken = () => over(body) || [...blk.querySelectorAll('.card,.tbl-wrap,li,td,th,h3,p')].some(over);
      if (!(H > 0) || used() > 0.78) { blk.style.alignSelf = keep; continue; }
      blk.classList.add('dense');
      let fz = 1;
      for (const f of [1.08, 1.16, 1.25, 1.35, 1.45]) {
        blk.style.setProperty('--fz', f);
        if (used() > 0.88 || broken()) { blk.style.setProperty('--fz', fz); break; }
        fz = f;
      }
      blk.style.alignSelf = keep;
      blk.classList.add('fill');
      if (broken()) { blk.classList.remove('fill', 'dense'); blk.style.removeProperty('--fz'); }
    }
  }
  const UI_EN = { prev: 'Previous', next: 'Next', overviewBtn: 'Overview', notesBtn: 'Notes', full: 'Fullscreen', hide: 'Hide controls' };
  function localise() {
    // Hand-written decks (Mode B) copy the French shell: relabel the controls for any other language.
    if (/^fr/i.test(root.lang || 'fr') || $('prev')?.getAttribute('aria-label') !== 'Précédent') return;
    const keys = { prev: '←', next: '→', overviewBtn: 'O', notesBtn: 'N', full: 'F', hide: 'H' };
    for (const [id, t] of Object.entries(UI_EN)) { const b = $(id); if (b) { b.setAttribute('aria-label', t); b.title = `${t} (${keys[id]})`; } }
    controls.setAttribute('aria-label', 'Controls');
    recover.setAttribute('aria-label', 'Show controls');
    document.querySelectorAll('[data-close]').forEach(b => { b.textContent = 'Close ×'; });
    $('notesPanel')?.setAttribute('aria-label', 'Notes');
    $('overview')?.setAttribute('aria-label', 'Overview');
    const h = $('overview')?.querySelector('h2'); if (h) h.textContent = 'Overview';
    root.dataset.msgFull = "Fullscreen unavailable: use the browser's own fullscreen.";
  }

  const fit = () => {
    const s = Math.min(innerWidth / 1600, innerHeight / 900);
    stage.style.transform = `translate(-50%,-50%) scale(${s})`;
  };

  /* Count-up: the HTML already contains the exact final text (print, no-JS and reduced
     motion show it). Animation only interpolates, then restores data-final verbatim. */
  function countUp(el) {
    const to = Number(el.dataset.to), dec = Number(el.dataset.dec || 0);
    const final = el.dataset.final ?? el.textContent;
    if (!Number.isFinite(to) || !motionOn()) { el.textContent = final; return; }
    const loc = el.dataset.loc || root.lang || 'fr';
    const nf = new Intl.NumberFormat(loc, { minimumFractionDigits: dec, maximumFractionDigits: dec });
    const pre = el.dataset.pre || '', suf = el.dataset.suf || '', sign = el.dataset.sign === '1';
    const dur = Math.min(1400, Number(el.dataset.dur || 1100)), delay = Math.min(1200, Number(el.dataset.d || 0));
    const t0 = performance.now() + delay;
    const fmt = v => pre + (sign && v > 0 ? '+' : '') + nf.format(v).replace('-', '−') + suf;
    el.textContent = fmt(0);
    const tick = now => {
      const p = Math.max(0, Math.min(1, (now - t0) / dur));
      const e = 1 - Math.pow(1 - p, 3);
      if (p < 1) { el.textContent = fmt(to * e); const id = requestAnimationFrame(tick); raf.add(id); }
      else el.textContent = final;
    };
    raf.add(requestAnimationFrame(tick));
  }
  function stopCounters() { raf.forEach(cancelAnimationFrame); raf.clear(); }
  function finishSlide(s = slides[index]) {
    stopCounters();
    s.querySelectorAll('[data-to]').forEach(el => { el.textContent = el.dataset.final ?? el.textContent; });
    s.getAnimations?.({ subtree: true }).forEach(a => { try { a.finish(); } catch (_) {} });
  }

  function show(n, opts = {}) {
    n = Math.max(0, Math.min(slides.length - 1, Math.trunc(Number(n) || 0)));
    const changed = n !== index || opts.force;
    stopCounters();
    slides.forEach((s, i) => {
      const on = i === n;
      if (on && changed && s.classList.contains('active')) { s.classList.remove('active'); void s.offsetWidth; }
      s.classList.toggle('active', on);
      s.classList.toggle('past', i < n);
      s.setAttribute('aria-hidden', String(!on));
      s.inert = !on;
      if (!on) s.querySelectorAll('[data-to]').forEach(el => { el.textContent = el.dataset.final ?? el.textContent; });
    });
    index = n;
    slides[n].querySelectorAll('[data-to]').forEach(countUp);
    $('counter').textContent = `${n + 1} / ${slides.length}`;
    $('progress').style.width = `${100 * (n + 1) / slides.length}%`;
    $('prev').disabled = n === 0;
    $('next').disabled = n === slides.length - 1;
    $('notesTitle').textContent = `${n + 1}. ${label(slides[n])}`;
    $('noteText').textContent = slides[n].querySelector('.speaker-notes')?.textContent.trim() || '—';
    [...$('overviewGrid').children].forEach((b, i) => b.setAttribute('aria-current', String(i === n)));
    if (params.has('slide') || location.hash.startsWith('#/')) history.replaceState(null, '', `#/${n + 1}`);
  }

  function ui(hidden) {
    controls.hidden = hidden; recover.hidden = !hidden;
    document.body.classList.toggle('ui-off', hidden);
  }
  function close() {
    if (!modal) return;
    modal.hidden = true; modal = null;
    stage.inert = false; controls.inert = false; recover.inert = false;
    if (returnFocus?.isConnected && !returnFocus.hidden) returnFocus.focus();
    returnFocus = null;
  }
  function open(el) {
    if (modal === el) { close(); return; }
    if (modal) close();
    returnFocus = document.activeElement; modal = el;
    stage.inert = true; controls.inert = true; recover.inert = true;
    el.hidden = false; el.querySelector('button').focus();
  }
  function notify(msg) {
    const st = $('status'); st.textContent = msg; st.hidden = false;
    clearTimeout(statusTimer); statusTimer = setTimeout(() => { st.hidden = true; }, 3500);
  }
  async function full() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (root.requestFullscreen) await root.requestFullscreen();
      else notify(root.dataset.msgFull || 'Fullscreen unavailable');
    } catch { notify(root.dataset.msgFull || 'Fullscreen unavailable'); }
  }
  function wake() {
    document.body.classList.remove('idle');
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => { if (!modal && !controls.matches(':hover,:focus-within')) document.body.classList.add('idle'); }, 2600);
  }

  slides.forEach((s, i) => {
    const b = document.createElement('button'), num = document.createElement('small');
    num.textContent = String(i + 1).padStart(2, '0') + (s.dataset.section ? ' · ' + s.dataset.section : '');
    b.append(num, document.createTextNode(label(s)));
    b.onclick = () => { show(i); close(); };
    $('overviewGrid').append(b);
  });
  $('prev').onclick = () => show(index - 1);
  $('next').onclick = () => show(index + 1);
  $('overviewBtn').onclick = () => open($('overview'));
  $('notesBtn').onclick = () => open($('notesPanel'));
  $('full').onclick = full;
  $('hide').onclick = () => ui(true);
  recover.onclick = () => ui(false);
  document.querySelectorAll('[data-close]').forEach(b => { b.onclick = close; });
  if (!root.requestFullscreen || document.fullscreenEnabled === false) $('full').hidden = true;
  addEventListener('resize', fit);
  addEventListener('mousemove', wake, { passive: true });
  addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.isContentEditable) return;
    const k = e.key.toLowerCase();
    if (modal) {
      if (k === 'escape') { e.preventDefault(); close(); }
      else if (k === 'tab') {
        const bs = [...modal.querySelectorAll('button:not([disabled])')];
        if (e.shiftKey && document.activeElement === bs[0]) { e.preventDefault(); bs.at(-1)?.focus(); }
        else if (!e.shiftKey && document.activeElement === bs.at(-1)) { e.preventDefault(); bs[0]?.focus(); }
      }
      return;
    }
    if (k === ' ' && e.target.tagName === 'BUTTON') return;
    const fwd = ['arrowright', 'arrowdown', ' ', 'pagedown', 'enter'], back = ['arrowleft', 'arrowup', 'pageup', 'backspace'];
    if ([...fwd, ...back, 'home', 'end'].includes(k)) {
      if (k === 'enter' && e.target.tagName === 'BUTTON') return;
      e.preventDefault();
      show(k === 'home' ? 0 : k === 'end' ? slides.length - 1 : index + (fwd.includes(k) ? 1 : -1));
    } else if (k === 'f') full();
    else if (k === 'n') open($('notesPanel'));
    else if (k === 'o') open($('overview'));
    else if (k === 'h') ui(!controls.hidden);
    else if (k === 'r') show(index, { force: true });
    else if (/^[1-9]$/.test(k)) show(Number(k) - 1);
    wake();
  });
  stage.addEventListener('touchstart', e => { touch = e.touches.length === 1 ? [e.touches[0].clientX, e.touches[0].clientY] : null; }, { passive: true });
  stage.addEventListener('touchend', e => {
    if (!touch) return;
    const t = e.changedTouches[0];
    if (!t) { touch = null; return; }
    const dx = t.clientX - touch[0], dy = t.clientY - touch[1];
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.3) show(index + (dx < 0 ? 1 : -1));
    touch = null;
  }, { passive: true });
  stage.addEventListener('touchcancel', () => { touch = null; });
  addEventListener('beforeprint', () => slides.forEach(s => finishSlide(s)));

  root.classList.add('no-tr');  // initial placement of slides must not animate
  localise();
  // slide transitions: per slide data-transition, else the deck's <body data-transition>, else a cross-fade
  const TR = ['fade', 'slide', 'zoom', 'rise', 'none'];
  slides.forEach(s => {
    const t = s.dataset.transition || document.body.dataset.transition || 'fade';
    if (t !== 'fade' && TR.includes(t)) s.classList.add('tr-' + t);
  });
  root.classList.remove('motion');
  slides.forEach(densify);
  root.classList.toggle('motion', motionOn());
  fit();
  const fromHash = /^#\/(\d+)$/.exec(location.hash);
  const start = fromHash ? Number(fromHash[1]) : parseInt(params.get('slide'), 10) || 1;
  index = -1;
  show(Math.max(0, start - 1));
  if (params.get('clean') === '1') ui(true);
  void stage.offsetWidth;
  requestAnimationFrame(() => requestAnimationFrame(() => root.classList.remove('no-tr')));
  wake();
  window.DeckHTML = {
    version: root.dataset.deckhtml || '3',
    show, fit, finish: () => { finishSlide(); slides.forEach(s => s.getAnimations?.().forEach(a => { try { a.finish(); } catch (_) {} })); },
    restart: () => show(index, { force: true }),
    get index() { return index; }, get count() { return slides.length; },
  };
})();
