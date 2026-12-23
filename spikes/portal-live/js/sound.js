// Sound: off until asked for. Real recordings only (snd/LICENSES.md); every blow follows the stone that makes it.
import { ss } from './common.js';
const ONE = ['hit1', 'hit2', 'hit3', 'hit4', 'hit5', 'hit6', 'rumble', 'lock', 'fall', 'door'], LOOP = { wind: .30, hearth: .0, grind: 0, veil: 0, theme_a: .34 };
export class Sound {
  constructor(one = ONE, loop = LOOP) { this.one = one; this.loop = loop; this.on = false; this.b = {}; this.l = {}; this.last = 0; }
  async toggle() {
    this.on = !this.on; if (!this.c) { const A = window.AudioContext || window.webkitAudioContext; if (!A) return this.on = false; const c = this.c = new A(); this.out = c.createGain(); this.out.gain.value = 0; const k = c.createDynamicsCompressor(); k.threshold.value = -13; k.ratio.value = 5; k.attack.value = .004; k.release.value = .28; this.out.connect(k).connect(c.destination);
      const get = async (n) => { try { const r = await fetch(`snd/${n}.mp3`); this.b[n] = await c.decodeAudioData(await r.arrayBuffer()); return true; } catch { return false; } };
      const LOOP = this.loop; this.one.forEach(get); for (const n in LOOP) get(n).then((ok) => { if (!ok) return; const s = c.createBufferSource(), g = c.createGain(), L = this.b[n]; s.buffer = L; s.loop = true; s.loopStart = .05; s.loopEnd = n === 'theme_a' ? Math.min(80.05, L.duration) : n === 'wind' || n === 'hearth' ? Math.min(36.05, L.duration) : L.duration - .05; g.gain.value = 0; s.connect(g).connect(this.out); s.start(0, n === 'theme_a' ? 1 : Math.random() * 3); this.l[n] = g.gain; this.set(n, LOOP[n], n === 'theme_a' ? 3 : 1); }); }
    if (this.on) this.c.resume(); this.out.gain.setTargetAtTime(this.on ? .9 : 0, this.c.currentTime, this.on ? .5 : .15); return this.on;
  }
  set(n, v, k = .25) { const g = this.l[n]; if (g && Math.abs((g.to ?? -1) - v) > .004) { g.to = v; g.setTargetAtTime(v, this.c.currentTime, k); } }
  play(n, v = 1, pan = 0, rate = 1) { if (!this.on || !this.b[n]) return; const c = this.c, s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); s.buffer = this.b[n]; s.playbackRate.value = rate; g.gain.value = v; p.pan.value = Math.max(-1, Math.min(1, pan)); s.connect(g).connect(p).connect(this.out); s.start(); return g; }
  // what happens in the scene, by name; x is where, from -1 (left) to 1
  ev(n, k = 1, x = 0) {
    if (!this.on) return; const t = this.c.currentTime, R = Math.random;
    if (n === 'hit' || n === 'land') { if (t - this.last < .045) return; this.last = t; this.play('hit' + (1 + (R() * 6 | 0)), (n === 'hit' ? .5 : .42) * Math.min(1.3, .45 + k * .55), x, (n === 'hit' ? 1.05 : .82) - k * .10 + R() * .16); }
    else if (n === 'rise') { this.rum = this.play('rumble', .5); } else if (n === 'lock') { this.rum?.gain.setTargetAtTime(0, t, .5); this.play('lock', 1.05, .2); }
    else if (n === 'fall') { this.rum?.gain.setTargetAtTime(0, t, .3); this.play('fall', .25 + .6 * k, .2); } else if (n === 'door') this.play('door', .6, .2);
  }
  update(k, open, flying) { if (!this.c) return; this.set('hearth', .10 + .16 * k); this.set('grind', Math.min(.30, flying * .045), .12); this.set('veil', .05 * ss(.95, 1, k) + .34 * open, .5); this.set('wind', .30 - .08 * open); }
}
