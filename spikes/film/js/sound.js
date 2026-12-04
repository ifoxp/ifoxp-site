// Sound, off by default (a button turns it on; browsers allow audio only after a click): field recordings of the real
// thing (sound/LICENSES.md - public domain, radio aporee via the Internet Archive), each a 36 s seamless loop, mixed per
// station - the summit's blizzard wind, cold forest by the stones and the tower, the brook under snow, the falls' roar,
// the hut's hearth - and a soft gust on every move between stations. Made here: the fire's crackle while the hand burns
// the text and a low hum of the runes at the portal. A quiet music theme comes later (real instrument samples, no AI).
// The switch is the speaker icon next to the language switch (index.html .sound-btn): aria-pressed says on / off.
const LOOPS = ['wind', 'forest', 'stream', 'waterfall', 'hearth'];
const LOOP_S = 36.0;                                        // every loop's length; mp3 pads its ends, the loop points skip that
const MIX = {                                               // each layer's level where we stand (0..1); missing = silent
  summit: { wind: .9, forest: .15 },
  stones: { wind: .5, forest: .5, stream: .1 },
  tower: { forest: .7, stream: .35, wind: .2 },
  falls: { waterfall: 1, stream: .3, wind: .1 },
  portal: { forest: .5, wind: .3, hum: .25 },
  house: { hearth: .9, wind: .25 },
};
export function initSound() {
  const btn = document.querySelector('.sound-btn'); if (!btn) return;
  let ac = null, on = false, master, gains = {}, whoosh = null, at = null;
  let ext = new Audio().canPlayType('audio/ogg; codecs=opus') ? 'ogg' : 'mp3';
  const get = (name, e) => fetch(`sound/${name}.${e}`).then((r) => r.arrayBuffer()).then((b) => ac.decodeAudioData(b));
  const load = (name) => get(name, ext).catch(() => (ext === 'ogg' ? get(name, (ext = 'mp3')) : null)).catch(() => null);   // a Safari that says it plays opus but can't decode it: the mp3
  function loop(name, buf) {                                 // a layer: its buffer looping from its gain node, silent until mixed in
    const s = ac.createBufferSource(); s.buffer = buf; s.loop = true;
    const pad = buf.duration - LOOP_S > .03 ? .02506 : 0;    // an mp3 (36.05 s): LAME's 1105-sample delay at the head
    s.loopStart = pad; s.loopEnd = Math.min(buf.duration, pad + LOOP_S);
    s.connect(gains[name]); s.start(0, pad + Math.random() * 20);   // a random start: the stations never sound in step
  }
  function mix(id, t = 1.6) {                                // glide every layer to the station's level
    const m = MIX[id] || {};
    for (const [name, g] of Object.entries(gains)) g.gain.setTargetAtTime(m[name] || 0, ac.currentTime, t / 3);
  }
  function gust() {                                          // the soft air of the camera moving on
    if (!whoosh || !on) return;
    const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = whoosh; s.playbackRate.value = .9 + Math.random() * .2; g.gain.value = .5;
    s.connect(g).connect(master); s.start();
  }
  function start() {
    ac = new AudioContext(); master = ac.createGain(); master.gain.value = .7; master.connect(ac.destination);
    for (const name of [...LOOPS, 'hum']) { gains[name] = ac.createGain(); gains[name].gain.value = 0; gains[name].connect(master); }
    LOOPS.forEach((name) => load(name).then((buf) => buf && loop(name, buf)));
    load('whoosh').then((buf) => { whoosh = buf; });
    const hum = ac.createGain(); hum.gain.value = .06; hum.connect(gains.hum);   // the runes: a low fifth breathing slowly
    for (const f of [55, 82.5]) { const o = ac.createOscillator(); o.frequency.value = f; o.connect(hum); o.start(); }
    const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = .15; lg.gain.value = .03; lfo.connect(lg).connect(hum.gain); lfo.start();
    const crack = ac.createBiquadFilter(), cg = ac.createGain(); crack.type = 'bandpass'; crack.frequency.value = 2400; crack.Q.value = 2; cg.gain.value = .5; crack.connect(cg).connect(master);
    at = document.documentElement.dataset.at; mix(at, .3);
    setInterval(() => {                                      // where we stand (a move: the gust, then the new mix), and crackles while the hand burns the text
      const now = document.documentElement.dataset.at;
      if (now !== at) { at = now; gust(); mix(at); }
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
    if (!ac) start(); on = !on; master.gain.setTargetAtTime(on ? .7 : 0, ac.currentTime, .3);
    if (on && ac.state === 'suspended') ac.resume();
    btn.setAttribute('aria-pressed', String(on));
  });
  // a hidden tab (phone locked, app switched) goes quiet and wakes as it was
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) ac.suspend(); else if (on) ac.resume(); });
}
