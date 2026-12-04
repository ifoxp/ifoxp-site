// Sound, off by default (a button turns it on; browsers allow audio only after a click). Field recordings of the real
// thing (sound/LICENSES.md - public domain, radio aporee via the Internet Archive), 36 s seamless loops, placed in the
// world: the falls, the brook under snow, the hut's hearth and the runes' hum each sound from where they stand (HRTF
// panners; the listener is the station's camera, gliding to the next on a move), fading with distance and dulled by the
// air on the way (the owner: the falls roared at the hut, a world away). The wind and the cold forest are the bed all
// round, mixed per station; a soft gust on every move; the fire's crackle while the hand burns the text. In front: a
// quiet theme in D, 80 s looped, composed note by note and played from recordings of real instruments (VSCO 2 CE, CC0 -
// sound/THEME.md); ?theme=b for the violin-and-horn one.
// The switch is the speaker icon next to the language switch (index.html .sound-btn): aria-pressed says on / off.
const LOOP_S = 36.0, THEME_S = 80.0;                        // the loops' lengths; mp3 pads its ends, the loop points skip that
const THEME = new URLSearchParams(location.search).get('theme') === 'b' ? 'theme_b' : 'theme_a';
const VOLUME = .3;                                          // the whole at most this loud, behind a limiter: under the visitor's own music
const THEME_GAIN = .55;                                     // the music in front ...
const BED = {                                               // ... the wind and forest behind it, all round (per station, 0..1)
  summit: { wind: .3, forest: .12 },
  stones: { wind: .16, forest: .25 },
  tower: { wind: .1, forest: .3 },
  falls: { wind: .06, forest: .12 },
  portal: { wind: .1, forest: .22 },
  house: { wind: .1, forest: .2 },
};
// The stations' cameras (out/site/site.json: world metres, z up) - where the listener stands and looks.
const EAR = {
  summit: { at: [-150.1, 34.0, 70.0], fwd: [.402, .902, -.156], up: [.064, .143, .988] },
  stones: { at: [-100.0, 109.0, 19.6], fwd: [.351, .912, -.212], up: [.076, .198, .977] },
  tower: { at: [-64.6, 103.5, 45.5], fwd: [.468, .875, -.127], up: [.06, .112, .992] },
  falls: { at: [96.5, 231.3, 3.8], fwd: [.32, .922, .216], up: [-.071, -.204, .976] },
  portal: { at: [23.4, 122.8, 6.1], fwd: [.616, .739, .271], up: [-.174, -.209, .962] },
  house: { at: [-112.2, 305.1, 35.0], fwd: [-.669, .705, .233], up: [.16, -.169, .973] },
};
// What sounds where: ref = the distance it is heard at full level (a big falls far, a hearth only up close); wall = the
// hut's logs between the hearth and us (a low-pass). The falls stand 80 m ahead of their lens (stations.py), the portal
// 19 m; the brook runs from the falls' pool to the rapids' end at (-23, 221).
const SRC = [
  { name: 'waterfall', at: [122, 305, 12], ref: 30, gain: 1 },
  { name: 'stream', at: [55, 268, 4], ref: 10, gain: .7 },
  { name: 'stream', at: [-23, 221, 8], ref: 10, gain: .7, from: 17 },
  { name: 'hearth', at: [-128, 321, 36], ref: 4, gain: .9, wall: 1400 },
  { name: 'hum', at: [35, 137, 8], ref: 6, gain: 1 },
];
const W = ([x, y, z]) => [x, z, -y];                        // world (z up) -> Web Audio (y up)
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
export function initSound() {
  const btn = document.querySelector('.sound-btn'); if (!btn) return;
  let ac = null, on = false, master, bed = {}, srcs = [], theme, whoosh = null, at = null;
  let ext = new Audio().canPlayType('audio/ogg; codecs=opus') ? 'ogg' : 'mp3';
  const get = (name, e) => fetch(`sound/${name}.${e}`).then((r) => r.arrayBuffer()).then((b) => ac.decodeAudioData(b));
  const cache = {};
  const load = (name) => (cache[name] ??= get(name, ext).catch(() => (ext === 'ogg' ? get(name, (ext = 'mp3')) : null)).catch(() => null));   // a Safari that says it plays opus but can't decode it: the mp3
  function play(buf, out, len = LOOP_S, from = Math.random() * 20) {   // a buffer looping into out
    const s = ac.createBufferSource(); s.buffer = buf; s.loop = true;
    const pad = buf.duration - len > .03 ? .02506 : 0;      // an mp3 (36.05 s): LAME's 1105-sample delay at the head
    s.loopStart = pad; s.loopEnd = Math.min(buf.duration, pad + len);
    s.connect(out); s.start(0, pad + from);                  // the nature loops start anywhere: no two layers in step
  }
  function ear(id, t) {                                      // the listener to a station's lens over t seconds; each source's air
    const e = EAR[id]; if (!e) return; const L = ac.listener, now = ac.currentTime, [px, py, pz] = W(e.at), [fx, fy, fz] = W(e.fwd), [ux, uy, uz] = W(e.up);
    if (L.positionX) {
      [[L.positionX, px], [L.positionY, py], [L.positionZ, pz], [L.forwardX, fx], [L.forwardY, fy], [L.forwardZ, fz], [L.upX, ux], [L.upY, uy], [L.upZ, uz]]
        .forEach(([p, v]) => { p.cancelScheduledValues(now); p.setValueAtTime(p.value, now); p.linearRampToValueAtTime(v, now + t); });
    } else { L.setPosition(px, py, pz); L.setOrientation(fx, fy, fz, ux, uy, uz); }   // older Safari: no ramps
    for (const s of srcs) {                                  // far = dull: the air takes the highs (16 kHz close, ~2 kHz at 250 m)
      const d = dist(e.at, s.at); s.air.frequency.setTargetAtTime(Math.min(s.wall || 20000, 16000 * Math.exp(-d / 120) + 300), now, t / 2);
    }
    const m = BED[id] || {}; for (const [name, g] of Object.entries(bed)) g.gain.setTargetAtTime(m[name] || 0, now, t / 2);
  }
  function gust() {                                          // the soft air of the camera moving on
    if (!whoosh || !on) return;
    const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = whoosh; s.playbackRate.value = .9 + Math.random() * .2; g.gain.value = .35;
    s.connect(g).connect(master); s.start();
  }
  function start() {
    ac = new AudioContext(); master = ac.createGain(); master.gain.value = VOLUME;
    const lim = ac.createDynamicsCompressor(); lim.threshold.value = -24; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = .005; lim.release.value = .3;
    master.connect(lim).connect(ac.destination);
    for (const name of ['wind', 'forest']) { bed[name] = ac.createGain(); bed[name].gain.value = 0; bed[name].connect(master); load(name).then((b) => b && play(b, bed[name])); }
    for (const s of SRC) {                                   // source -> its level -> the air (and walls) -> where it stands
      const p = ac.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = s.ref; p.rolloffFactor = 1; p.maxDistance = 2000;
      const [x, y, z] = W(s.at); if (p.positionX) { p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z; } else p.setPosition(x, y, z);
      s.air = ac.createBiquadFilter(); s.air.type = 'lowpass'; s.air.Q.value = .5; s.air.frequency.value = 2000;
      const g = ac.createGain(); g.gain.value = s.gain; g.connect(s.air).connect(p).connect(master); srcs.push(s);
      if (s.name === 'hum') {                                // the runes: a low fifth breathing slowly, made here
        const h = ac.createGain(); h.gain.value = .08; h.connect(g);
        for (const f of [55, 82.5]) { const o = ac.createOscillator(); o.frequency.value = f; o.connect(h); o.start(); }
        const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = .15; lg.gain.value = .04; lfo.connect(lg).connect(h.gain); lfo.start();
      } else load(s.name).then((b) => b && play(b, g, LOOP_S, s.from ?? Math.random() * 20));
    }
    theme = ac.createGain(); theme.gain.value = THEME_GAIN; theme.connect(master);
    load(THEME).then((b) => b && play(b, theme, THEME_S, 0));   // the theme from its first bar (it opens on the drone)
    load('whoosh').then((b) => { whoosh = b; });
    const crack = ac.createBiquadFilter(), cg = ac.createGain(); crack.type = 'bandpass'; crack.frequency.value = 2400; crack.Q.value = 2; cg.gain.value = .5; crack.connect(cg).connect(master);
    at = document.documentElement.dataset.at; ear(at, .05);
    setInterval(() => {                                      // where we stand (a move: the gust, the ear glides on), and crackles while the hand burns the text
      const now = document.documentElement.dataset.at;
      if (now !== at) { at = now; gust(); ear(at, 1.4); }
      if (document.documentElement.classList.contains('fire-hand') && Math.random() < .35) {
        const n = Math.max(1, ac.sampleRate * .012 | 0), b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0);
        for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3;
        const s = ac.createBufferSource(); s.buffer = b; s.connect(crack); s.start();
      }
    }, 90);
  }
  btn.addEventListener('click', () => {
    // iOS: the context is made and resumed inside the tap (its rule for audio); 'playback' lets a visitor who turned
    // the sound on hear it with the phone's silent switch on (Safari's default for web audio is to obey the switch)
    if (on === false && navigator.audioSession) try { navigator.audioSession.type = 'playback'; } catch { /* older Safari */ }
    if (!ac) start(); on = !on; master.gain.setTargetAtTime(on ? VOLUME : 0, ac.currentTime, .3);
    if (on && ac.state === 'suspended') ac.resume();
    btn.setAttribute('aria-pressed', String(on));
  });
  // a hidden tab (phone locked, app switched) goes quiet and wakes as it was
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) ac.suspend(); else if (on) ac.resume(); });
}
