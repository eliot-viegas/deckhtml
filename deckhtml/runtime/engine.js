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

  fit();
  const fromHash = /^#\/(\d+)$/.exec(location.hash);
  const start = fromHash ? Number(fromHash[1]) : parseInt(params.get('slide'), 10) || 1;
  index = -1;
  show(Math.max(0, start - 1));
  if (params.get('clean') === '1') ui(true);
  wake();
  window.DeckHTML = {
    version: root.dataset.deckhtml || '3',
    show, fit, finish: () => finishSlide(),
    restart: () => show(index, { force: true }),
    get index() { return index; }, get count() { return slides.length; },
  };
})();
