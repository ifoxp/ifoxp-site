// Sound, off by default (a button turns it on; browsers allow audio only after a click): all made in the browser from
// noise, no files - the wind (a slow swell), the fire's crackle while the hand moves over the text, and at the falls
// station the roar of water. The test build's guess at the mood; real recordings can replace it later.
// The switch is the speaker icon next to the language switch (index.html .sound-btn): aria-pressed says on / off.
export function initSound() {
  const btn = document.querySelector('.sound-btn'); if (!btn) return;
  let ac = null, on = false, master;
  function noise() { const b = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), d = b.getChannelData(0); let p = 0;
    for (let i = 0; i < d.length; i++) { p = .98 * p + .02 * (Math.random() * 2 - 1); d[i] = p * 6 + (Math.random() * 2 - 1) * .15; }   // brownish
    const s = ac.createBufferSource(); s.buffer = b; s.loop = true; s.start(); return s; }
  function start() {
    ac = new AudioContext(); master = ac.createGain(); master.gain.value = .6; master.connect(ac.destination);
    const wind = noise(), wf = ac.createBiquadFilter(), wg = ac.createGain(); wf.type = 'lowpass'; wf.frequency.value = 500; wg.gain.value = .25;
    wind.connect(wf).connect(wg).connect(master);
    const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = .07; lg.gain.value = .18; lfo.connect(lg).connect(wg.gain); lfo.start();   // the swell
    const lfo2 = ac.createOscillator(), lg2 = ac.createGain(); lfo2.frequency.value = .11; lg2.gain.value = 250; lfo2.connect(lg2).connect(wf.frequency); lfo2.start();
    const fall = noise(), ff = ac.createBiquadFilter(), fg = ac.createGain(); ff.type = 'bandpass'; ff.frequency.value = 700; ff.Q.value = .5; fg.gain.value = 0;
    fall.connect(ff).connect(fg).connect(master);
    const crack = ac.createBiquadFilter(), cg = ac.createGain(); crack.type = 'bandpass'; crack.frequency.value = 2400; crack.Q.value = 2; cg.gain.value = .5; crack.connect(cg).connect(master);
    setInterval(() => {                                        // the falls' roar where we stand, and crackles while the hand burns the text
      const at = document.documentElement.dataset.at; fg.gain.setTargetAtTime(at === 'falls' ? .5 : 0, ac.currentTime, .8);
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
    if (!ac) start(); on = !on; master.gain.setTargetAtTime(on ? .6 : 0, ac.currentTime, .3);
    if (on && ac.state === 'suspended') ac.resume();
    btn.setAttribute('aria-pressed', String(on));
  });
  // a hidden tab (phone locked, app switched) goes quiet and wakes as it was
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) ac.suspend(); else if (on) ac.resume(); });
}
