// The page's own motion around the film: the gate (a flashlight over carved runes; the click that unlocks sound),
// text that appears only when the camera stands still (blur-in, a wiping caret, words decoding out of runes),
// and sound made in the browser (wind that muffles while the camera flies, a soft chime on hover).
(() => {
  const root = document.documentElement, KT = window.KT;
  const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };

  // ---------- sound ----------
  const SND = (window.SND = { on: false });
  let ac = null, lp = null, gain = null;
  function startSound() {
    if (ac) { ac.resume(); return; }
    ac = new AudioContext();
    const len = ac.sampleRate * 4, buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0);
    let b0 = 0, b1 = 0;   // brownish noise: wind, not hiss
    for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; b0 = .997 * b0 + w * .05; b1 = .9 * b1 + w * .02; d[i] = (b0 + b1) * 1.6; }
    const src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
    const bp = ac.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 520; bp.Q.value = .5;
    lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2600;
    gain = ac.createGain(); gain.gain.value = 0;
    src.connect(bp).connect(lp).connect(gain).connect(ac.destination); src.start();
    // gusts: a slow wobble of the band and the level
    const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = .09; lg.gain.value = 260; lfo.connect(lg).connect(bp.frequency); lfo.start();
    gain.gain.setTargetAtTime(.16, ac.currentTime, 1.2);
    SND.on = true;
  }
  SND.toggle = () => {
    if (!ac) { startSound(); store.set('snd', '1'); return; }
    SND.on = !SND.on; store.set('snd', SND.on ? '1' : '0');
    gain.gain.setTargetAtTime(SND.on ? .16 : 0, ac.currentTime, .4);
  };
  SND.chime = (hi = 1) => {
    if (!ac || !SND.on) return;
    const t = ac.currentTime;
    for (const [f, v] of [[660 * hi, .05], [990 * hi, .025]]) {
      const o = ac.createOscillator(), g = ac.createGain(); o.type = 'sine'; o.frequency.value = f;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .01); g.gain.exponentialRampToValueAtTime(.0001, t + .9);
      o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 1);
    }
  };
  // the camera flying: the wind closes down, then opens again on arrival
  new MutationObserver(() => {
    if (!lp) return;
    const fly = root.classList.contains('flying');
    lp.frequency.setTargetAtTime(fly ? 520 : 2600, ac.currentTime, fly ? .25 : .6);
    gain.gain.setTargetAtTime(SND.on ? (fly ? .24 : .16) : 0, ac.currentTime, .5);
  }).observe(root, { attributes: true, attributeFilter: ['class'] });
  document.addEventListener('pointerover', (e) => { const el = e.target.closest('[data-chime]'); if (el && !el.contains(e.relatedTarget)) SND.chime(+el.dataset.chime || 1); });

  // ---------- the gate ----------
  const gate = document.getElementById('gate');
  if (gate && new URLSearchParams(location.search).has('shot')) root.classList.add('gate-open');   // test views skip the gate
  if (gate) {
    gate.addEventListener('pointermove', (e) => { gate.style.setProperty('--gx', `${e.clientX}px`); gate.style.setProperty('--gy', `${e.clientY}px`); });
    gate.querySelectorAll('[data-enter]').forEach((b) => b.addEventListener('click', () => {
      if (b.dataset.enter === 'sound') startSound();
      root.classList.add('gate-open'); dispatchEvent(new Event('gate:open'));
    }));
  }

  // ---------- text at rest ----------
  const RUNES = 'ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ';
  function decode(el) {
    const text = el.dataset.text ?? (el.dataset.text = el.textContent);
    const chars = [...text], start = performance.now();
    const at = chars.map((c, i) => (c === ' ' ? 0 : 120 + i * 26 + Math.random() * 260));
    let lastSwap = 0, rnd = chars.map(() => RUNES[Math.random() * RUNES.length | 0]);
    const step = (now) => {
      const t = now - start;
      if (now - lastSwap > 45) { rnd = rnd.map((r, i) => (Math.random() < .35 ? RUNES[Math.random() * RUNES.length | 0] : r)); lastSwap = now; }
      let done = true, s = '';
      chars.forEach((c, i) => { if (t >= at[i]) s += c; else { done = false; s += c === ' ' ? ' ' : (Math.random() < .5 ? KT.rune(c) : rnd[i]); } });
      el.textContent = s;
      if (!done && el.isConnected) requestAnimationFrame(step); else el.textContent = text;
    };
    requestAnimationFrame(step);
  }
  window.FILM.arrive.push((id) => {
    const st = document.getElementById(id);
    if (!st) return;
    st.querySelectorAll('[data-rv]').forEach((el, i) => { el.style.setProperty('--rv', i); el.classList.remove('rv-in'); void el.offsetWidth; el.classList.add('rv-in'); });
    if (!root.classList.contains('rm')) st.querySelectorAll('[data-decode]').forEach((el) => { delete el.dataset.text; decode(el); });
  });
})();
