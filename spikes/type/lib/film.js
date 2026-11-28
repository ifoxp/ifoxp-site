// The film page from «Макет Мідгарду»: the intro plays once, then each scroll step flies the camera to a station
// (a short clip) and that station's text appears. The text itself is drawn by the variant: it sets
// window.RENDER(id, sectionEl, t, data) and styles .station.here. Text comes from lib/kinetic.js (i18n by key).
// Testing aid: ?shot=<station> skips the intro and shows that station over a still (posters/<id>.jpg).
(() => {
  const root = document.documentElement, KT = window.KT;
  const ORDER = ['summit', 'stones', 'tower', 'falls', 'portal', 'house'];
  const DATA = {
    summit: { kind: 'hero' },
    stones: { ch: 1, items: ['agents', 'volumes', 'planning', 'powerline', 'research'], more: true },
    tower: { ch: 2, items: ['nfs', 'kermo', 'silica', 'admin'] },
    falls: { ch: 3, items: ['racing', 'leyfall', 'nfc', 'quickstack', 'jams'] },
    portal: { ch: 4, kind: 'about' },
    house: { ch: 5, kind: 'contact' },
  };
  const PROJ = {
    agents: { stack: 'Node.js · Claude · Gemini · GPT', year: '2025–2026', tier: 'leg' },
    volumes: { stack: 'Python · Flask · python-docx', year: '2026', tier: 'leg' },
    planning: { stack: 'Python · FastAPI · PostgreSQL · Ruby', year: '2026', tier: 'epic' },
    powerline: { stack: 'JavaScript · C# · AutoCAD', year: '2025–2026', tier: 'epic' },
    research: { stack: 'Node.js · Claude · RDKit', year: '2026', tier: 'epic' },
    nfs: { stack: 'Python · C · WebAssembly · WebGPU · Rust', year: '2026', tier: 'leg' },
    kermo: { stack: 'Rust · Tauri · Kotlin · QUIC', year: '2026', tier: 'leg' },
    silica: { stack: 'C# · .NET 9 · WPF', year: '2026', tier: 'rare' },
    admin: { stack: 'FastAPI · SvelteKit · SQLite', year: '2026', tier: 'epic' },
    racing: { stack: 'Python · PyTorch · PPO', year: '2026', tier: 'rare' },
    leyfall: { stack: 'Java · Fabric · Python', year: '2026', tier: 'epic' },
    nfc: { stack: 'Python · MicroPython · Pico', year: '2026', tier: 'rare' },
    quickstack: { stack: 'Java · Fabric · NeoForge', year: '2026', tier: 'rare' },
    jams: { stack: 'Unity · C#', year: '2025', tier: 'rare' },
  };
  const t = (k) => (KT.dict && KT.dict[k]) ?? '';
  const sections = ORDER.map((id) => document.getElementById(id));
  // h('div.card', { 'data-x': 1 }, child, 'text') — a tiny element builder for the variants (text only, no HTML)
  function h(spec, attrs, ...kids) {
    const [tag, ...cls] = spec.split('.');
    const el = document.createElement(tag || 'div');
    if (cls.length) el.className = cls.join(' ');
    if (attrs != null && (typeof attrs !== 'object' || attrs instanceof Node || Array.isArray(attrs))) { kids.unshift(attrs); attrs = null; }
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) el.setAttribute(k, v);
    for (const k of kids.flat()) if (k != null && k !== false) el.append(k instanceof Node ? k : String(k));
    return el;
  }
  const FILM = (window.FILM = { ORDER, DATA, PROJ, t, h, current: 0, arrive: [] });
  // Element.append prints null as text; patch it once so the variants can pass optional children
  const ap = Element.prototype.append;
  Element.prototype.append = function (...k) { return ap.apply(this, k.flat(Infinity).filter((x) => x != null && x !== false)); };

  // ---------- drawing the text ----------
  const dots = document.getElementById('dots');
  function renderAll() {
    sections.forEach((s) => { if (window.RENDER) { s.textContent = ''; window.RENDER(s.id, s, t, DATA[s.id]); } });
    if (dots) dots.innerHTML = '';
    if (dots) ORDER.forEach((id, i) => {
      const a = document.createElement('a'); a.href = `#${id}`;
      const sp = document.createElement('span'); sp.textContent = t(`st.${id}`); const dot = document.createElement('i');
      a.append(sp, dot); dots.append(a);
    });
    mark(); KT.splitAll(); KT.measure();
  }
  const mark = () => dots && [...dots.children].forEach((a, i) => a.setAttribute('aria-current', String(i === FILM.current)));
  document.addEventListener('click', async (e) => {   // copy buttons drawn by the variants
    const b = e.target.closest('[data-copy]'); if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch { /* the address stays selectable */ }
    const was = b.textContent; b.textContent = t('ui.copied') || '✓'; setTimeout(() => (b.textContent = was), 1400);
  });

  // ---------- the film ----------
  const vids = [document.getElementById('v0'), document.getElementById('v1')];
  const still = document.querySelector('.film .still');
  let front = 0, target = 0, busy = false;
  const intro = vids[0];
  const shot = new URLSearchParams(location.search).get('shot');

  const show = () => {
    sections.forEach((s, i) => s.classList.toggle('here', i === FILM.current)); mark();
    root.classList.toggle('at-summit', FILM.current === 0 && !root.classList.contains('intro-on'));
    root.dataset.station = ORDER[FILM.current];
    if (!shot) history.replaceState(null, '', `#${ORDER[FILM.current]}`);
    FILM.arrive.forEach((fn) => fn(ORDER[FILM.current]));
  };
  const hide = () => { sections.forEach((s) => s.classList.remove('here')); root.classList.remove('at-summit'); };
  const arrive = () => {
    if (!root.classList.contains('intro-on')) return;
    if (intro.duration) { intro.pause(); intro.currentTime = intro.duration - .02; }
    root.classList.remove('intro-on'); scrollTo({ top: 0, behavior: 'instant' });
    show(); preload();
  };

  const urls = {};
  async function preload() {
    for (let i = 0; i < ORDER.length - 1; i++) for (const n of [`${ORDER[i]}-${ORDER[i + 1]}`, `${ORDER[i + 1]}-${ORDER[i]}`]) {
      try { urls[n] = URL.createObjectURL(await (await fetch(`${n}.mp4`)).blob()); } catch { urls[n] = `${n}.mp4`; }
    }
  }
  const once = (el, ev) => new Promise((r) => el.addEventListener(ev, r, { once: true }));
  const film = document.querySelector('.film');
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const pace = () => (Math.abs(target - FILM.current) > 1 ? 2.5 : 1);
  vids.forEach((v) => v.addEventListener('timeupdate', () => { if (busy && !v.paused) v.playbackRate = pace(); }));
  async function fly(name) {
    const back = vids[1 - front];
    back.src = urls[name] || `${name}.mp4`; back.playbackRate = pace();
    await once(back, 'loadeddata');
    back.classList.add('on'); vids[front].classList.remove('on'); front = 1 - front;
    back.play().catch(() => {}); await once(back, 'ended');
  }
  async function dissolve(i) {
    const back = vids[1 - front];
    const n = i < ORDER.length - 1 ? `${ORDER[i]}-${ORDER[i + 1]}` : `${ORDER[i]}-${ORDER[i - 1]}`;
    back.src = urls[n] || `${n}.mp4`; await once(back, 'loadeddata'); back.pause(); back.currentTime = 0;
    film.classList.add('dissolve'); back.classList.add('on'); vids[front].classList.remove('on'); front = 1 - front;
    await sleep(460); film.classList.remove('dissolve');
  }
  async function run() {
    if (busy) return; busy = true; hide(); root.classList.add('flying');
    while (FILM.current !== target) {
      if (Math.abs(target - FILM.current) >= 3) { await dissolve(target); FILM.current = target; mark(); break; }
      const next = FILM.current + Math.sign(target - FILM.current);
      await fly(`${ORDER[FILM.current]}-${ORDER[next]}`);
      FILM.current = next; mark();
    }
    busy = false;
    if (FILM.current !== target) run(); else { root.classList.remove('flying'); lockUntil = performance.now() + 220; show(); }
  }
  // the wheel as in a game: one notch is one flight to the next stop; trackpad inertia is swallowed while flying
  let acc = 0, lockUntil = 0;
  const go = (i) => { i = Math.max(0, Math.min(ORDER.length - 1, i)); scrollTo({ top: sections[i].offsetTop, behavior: 'instant' }); };
  FILM.go = (id) => go(typeof id === 'number' ? id : ORDER.indexOf(id));
  if ('wheel' in root.dataset) {
    addEventListener('wheel', (e) => {
      if (root.classList.contains('intro-on') || e.ctrlKey) return;
      e.preventDefault();
      if (busy || performance.now() < lockUntil) { acc = 0; return; }
      acc += e.deltaY;
      if (Math.abs(acc) > 25) { go(target + Math.sign(acc)); acc = 0; lockUntil = performance.now() + 400; }
    }, { passive: false });
    addEventListener('keydown', (e) => {
      if (root.classList.contains('intro-on') || e.target.closest('input, textarea')) return;
      const k = { ArrowDown: 1, PageDown: 1, ' ': 1, ArrowUp: -1, PageUp: -1 }[e.key];
      if (k) { e.preventDefault(); if (!busy) go(target + k); }
    });
  }

  function start() {
    if (shot && ORDER.includes(shot)) {   // test view: no intro, no flight
      FILM.current = target = ORDER.indexOf(shot);
      still.src = shot === 'summit' ? 'f900.jpg' : `posters/${shot}.jpg`; still.classList.add('pin');
      vids.forEach((v) => v.classList.remove('on'));
      sections[FILM.current].scrollIntoView({ behavior: 'instant' });
      root.classList.remove('intro-on'); show(); return;
    }
    intro.addEventListener('ended', arrive); intro.addEventListener('error', arrive);
    const play = () => intro.play().catch(() => setTimeout(arrive, 300));
    // a gate in front of the film (it unlocks sound) holds the intro until the visitor enters
    if (document.getElementById('gate') && !root.classList.contains('gate-open')) addEventListener('gate:open', play, { once: true }); else play();
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting || root.classList.contains('intro-on')) return;
      target = sections.indexOf(e.target); run();
    }), { threshold: .6 });
    sections.forEach((s) => io.observe(s));
  }
  document.getElementById('skip')?.addEventListener('click', () => { if (intro.readyState >= 1) arrive(); else intro.addEventListener('loadedmetadata', arrive, { once: true }); });

  root.classList.add('intro-on');
  KT.hooks.ready = () => { renderAll(); start(); };
  KT.hooks.swap = (apply) => new Promise((res) => {
    root.classList.add('swap');
    setTimeout(() => { apply(); renderAll(); show(); root.classList.remove('swap'); res(); }, 260);
  });
})();
