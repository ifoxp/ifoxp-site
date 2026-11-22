/**
 * What the fox does at each project: a little show of scenes (beats), played
 * in turn, each at one of the project's places (art: act_<slug>_<spot>, looking
 * at actlook_<slug>_<spot>); the fox hops between places. A beat maps time
 * (seconds since it started) to a pose and to effects the island plays round
 * it. Poses are angles in radians on the fox's pivots (art/scenes/islands/fox.py):
 * arms swing forward with `armL`/`armR` (0 hanging, PI/2 pointing ahead, PI
 * straight up) and out with `spreadL`/`R`; `lean` tips the body forward, `sit`
 * lowers it onto a seat, `lift` raises it, `spin` turns the whole fox round.
 */
export interface Pose {
  armL?: number; armR?: number; spreadL?: number; spreadR?: number;
  legs?: number; lean?: number; sit?: number; lift?: number;
  head?: number; turn?: number; jitter?: number; ears?: number; spin?: number;
}
export interface Fx {
  /** the fox's own effects: an electric crackle or a burst of confetti */
  sparks?: 'shock' | 'confetti' | 'none';
  /** 0..1: how hard the project's glowing parts flare */
  flare?: number;
  /** metres the project's glowing parts hop */
  hop?: number;
  /** 0..1: a yellow-white flash at the fox (the shock) */
  flash?: number;
  /** a line the fox says, shown on the project's screen */
  say?: string;
}
export interface Beat { name: string; spot: number; duration: number; at(k: number, t: number): { pose: Pose; fx: Fx } }

const wave = (t: number, f: number) => Math.sin(t * f);
const up = (t: number, f: number) => Math.max(0, Math.sin(t * f));
const ease = (a: number, b: number, k: number) => Math.min(1, Math.max(0, (k - a) / (b - a)));
const bump = (a: number, b: number, k: number) => (k > a && k < b ? Math.sin(Math.PI * (k - a) / (b - a)) : 0);
const beat = (name: string, spot: number, duration: number, at: Beat['at']): Beat => ({ name, spot, duration, at });

const LINES = ['Лисичка: траса погоджена ✓', 'Лисичка: кошторис до п’ятниці', 'Лисичка: хто бере тендер?', 'Лисичка: записую рішення…'];

/** two paws tapping keys */
const typing = (t: number) => ({ armL: 1.0 + 0.22 * up(t, 11), armR: 1.0 + 0.22 * up(t + 0.4, 11), spreadL: -0.2, spreadR: -0.2 });

export const ACTS: Record<string, Beat[]> = {
  'ai-chat-platform': [
    // paws up to the hologram, the core answers in full glow
    beat('feed', 0, 4, (_k, t) => ({
      pose: { armL: 2.5, armR: 2.5, spreadL: 0.3, spreadR: 0.3, lift: 0.15 + 0.05 * wave(t, 3), head: -0.3 },
      fx: { flare: 0.6 + 0.4 * wave(t, 4) } })),
    // types a question at a kiosk; the answer arrives and it cheers
    beat('ask', 1, 4.5, (k, t) => k < 0.6
      ? { pose: { ...typing(t), lean: 0.2, head: 0.25 }, fx: { flare: 0.2 } }
      : { pose: { armL: 2.7, armR: 2.7, spreadL: 0.5, spreadR: 0.5, lift: 0.18 * bump(0.6, 0.9, k), ears: 0.8, head: -0.2 }, fx: { flare: 1, hop: 0.05 * bump(0.6, 0.9, k) } }),
    // catches one of the agents' tools off its orbit and twirls with it
    beat('twirl', 2, 4.5, (k, t) => ({
      pose: { armR: 2.4, spreadR: 0.4, armL: 0.8 + 1.4 * ease(0.3, 0.45, k), spin: 2 * Math.PI * ease(0.4, 0.75, k), lift: 0.2 * bump(0.35, 0.8, k) + 0.04 * wave(t, 3), ears: 0.5 },
      fx: { flare: 0.4 + 0.6 * bump(0.4, 0.8, k) } })),
  ],
  'team-planning': [
    // a paw swipes a card across the board, twice
    beat('swipe', 0, 4, (k) => { const s = (k * 2) % 1; return {
      pose: { armR: 1.6, spreadR: -0.9 + 1.8 * ease(0.2, 0.7, s), armL: 0.3, lean: 0.15 },
      fx: { flare: s > 0.6 && s < 0.8 ? 1 : 0.2 } }; }),
    // helps at a desk: points at the monitor, nods, thumbs up
    beat('help', 1, 4, (k, t) => k < 0.7
      ? { pose: { armR: 1.3, armL: 0.3, lean: 0.3, head: 0.2 + 0.12 * wave(t, 5) }, fx: { flare: 0.2 } }
      : { pose: { armR: 2.7, spreadR: 0.2, head: -0.1, ears: 0.6, lift: 0.08 }, fx: { flare: 0.6 } }),
    // pushes the sync on the ERP cabinet; the pulse runs and it throws its paws up
    beat('sync', 2, 4, (k) => k < 0.5
      ? { pose: { armL: 1.5, armR: 1.5, spreadL: -0.2, spreadR: -0.2, lean: 0.25 * ease(0, 0.3, k) }, fx: { flare: 0.3 } }
      : { pose: { armL: 2.8, armR: 2.8, spreadL: 0.4, spreadR: 0.4, lift: 0.2 * bump(0.5, 0.9, k), ears: 1 }, fx: { flare: 1, hop: 0.05 * bump(0.5, 0.9, k) } }),
  ],
  'power-line-tools': [
    // looks through the theodolite, then points along the line
    beat('survey', 0, 4, (k) => k < 0.6
      ? { pose: { lean: 0.35, head: 0.3, armL: 1.2, armR: 1.2, spreadL: -0.3, spreadR: -0.3 }, fx: {} }
      : { pose: { armR: 2.5, spreadR: 0.3, head: -0.3, armL: 0.3, ears: 0.5 }, fx: { flare: 0.5 } }),
    // it touches the wire, gets a jolt, tumbles back, shakes it off
    beat('shock', 1, 4.5, (k, t) => {
      const reach = ease(0, 0.28, k), shock = k > 0.3 && k < 0.6, fall = ease(0.6, 0.72, k) * (1 - ease(0.85, 1, k));
      return {
        pose: shock
          ? { armL: 2.6, armR: 2.6, spreadL: 1.2, spreadR: 1.2, jitter: 0.25, ears: 1, legs: 0.6 * wave(t, 40) }
          : { armR: 2.2 * reach, lean: -0.9 * fall, lift: 0.2 * fall, ears: fall > 0 ? 0.6 : 0, head: 0.3 * fall },
        fx: shock ? { sparks: 'shock', flash: 0.6 + 0.4 * Math.abs(wave(t, 30)), flare: 1, hop: 0.05 } : { sparks: 'none', flash: 0 },
      };
    }),
    // draws the route profile on the drafting table
    beat('draw', 2, 4, (k, t) => ({
      pose: { armR: 1.1 + 0.15 * wave(t, 6), spreadR: 0.2 * wave(t, 3), armL: 0.7, lean: 0.3, head: 0.35 },
      fx: { flare: 0.3 + 0.5 * k } })),
  ],
  'calc-generator': [
    // tosses papers into the hopper, twice; the machine bounces and glows
    beat('feed', 0, 3.2, (k) => { const s = (k * 2) % 1; return {
      pose: { armR: s < 0.5 ? -0.8 + 3 * s : 0.7 + 2.2 * (1 - s), armL: 0.6, lean: 0.1 },
      fx: { flare: s > 0.5 ? 0.8 : 0.1, hop: s > 0.55 && s < 0.8 ? 0.08 : 0 } }; }),
    // heaves an old binder up off the pile, wobbling, and drops it
    beat('heave', 1, 4, (k, t) => k < 0.3
      ? { pose: { lean: 0.6 * ease(0, 0.2, k), armL: 1.0, armR: 1.0, spreadL: -0.2, spreadR: -0.2 }, fx: {} }
      : k < 0.8
        ? { pose: { armL: 2.4, armR: 2.4, spreadL: -0.15, spreadR: -0.15, lean: -0.15, lift: 0.08, jitter: 0.04, legs: 0.15 * wave(t, 9), ears: -0.5 }, fx: {} }
        : { pose: { armL: 0.4 + 0.3 * wave(t, 25), armR: 0.4 + 0.3 * wave(t + 1, 25), head: 0.1 }, fx: {} }),
    // points at the clock (two minutes!) and jumps for joy
    beat('clock', 2, 4, (k) => k < 0.45
      ? { pose: { armR: 2.3, spreadR: 0.2, head: -0.25, armL: 0.3 }, fx: { flare: 0.5 } }
      : { pose: { armL: 2.8, armR: 2.8, spreadL: 0.5, spreadR: 0.5, lift: 0.3 * Math.abs(Math.sin(Math.PI * 2 * (k - 0.45) / 0.55)), ears: 1 }, fx: { flare: 1, hop: 0.04 } }),
  ],
  'research-assistant': [
    // leans in to the microscope; eureka!
    beat('scope', 0, 4, (k, t) => k < 0.7
      ? { pose: { lean: 0.6, head: 0.4 + 0.05 * wave(t, 2), armL: 1.0, armR: 1.0 + 0.2 * wave(t, 3) }, fx: { flare: 0.4 } }
      : { pose: { armR: 2.8, spreadR: 0.2, head: -0.2, ears: 1, lift: 0.1 }, fx: { flare: 1 } }),
    // floats up to the bookcase, pulls a source and reads it
    beat('read', 1, 4.5, (k, t) => k < 0.3
      ? { pose: { armR: 2.0 * ease(0, 0.2, k), lean: -0.1 }, fx: {} }
      : { pose: { armL: 1.2, armR: 1.2, spreadL: -0.35, spreadR: -0.35, head: 0.35, turn: 0.15 * wave(t, 1.5) }, fx: { flare: 0.6 } }),
    // conducts the molecule like an orchestra
    beat('conduct', 2, 4, (_k, t) => ({
      pose: { armL: 2.0 + 0.4 * wave(t, 3), armR: 2.0 + 0.4 * wave(t + 1.5, 3), spreadL: 0.5, spreadR: 0.5, head: -0.25, lift: 0.05 * wave(t, 3) },
      fx: { flare: 0.6 + 0.4 * wave(t, 3) } })),
  ],
  'meeting-notes': [
    // sits down and talks; its words land in the transcript
    beat('talk', 0, 8, (k, t) => ({
      pose: { sit: 1, legs: -1.4, armL: 0.9 + 0.5 * up(t, 4), armR: 0.9 + 0.5 * up(t + 1, 3.3), head: 0.1 * wave(t, 6), spreadL: 0.3, spreadR: 0.3 },
      fx: { flare: 0.3, say: LINES[Math.floor(k * LINES.length) % LINES.length] } })),
    // stands by the screen and points at the decisions
    beat('point', 1, 4, (_k, t) => ({
      pose: { armR: 2.0, spreadR: 0.3, armL: 0.4, head: 0.1 * wave(t, 4) },
      fx: { flare: 0.5, say: 'Лисичка: рішення вже в підсумку ↑' } })),
    // a high five with the note-taker robot
    beat('five', 2, 2.8, (k) => { const s = (k * 2) % 1; return {
      pose: { armR: 2.9, spreadR: 0.2, lift: s < 0.3 ? 0.25 * s / 0.3 : 0.25 * (1 - ease(0.3, 1, s)), ears: 0.5 },
      fx: { flare: 0.6, hop: s > 0.25 && s < 0.6 ? 0.06 : 0 } }; }),
  ],
  'company-bot': [
    // waves; the robot answers with a hop and a glow
    beat('wave', 0, 3, (_k, t) => ({
      pose: { armL: 2.8, spreadL: 0.5 * wave(t, 10), armR: 0.4, head: 0.1 * wave(t, 5) },
      fx: { flare: 0.6, hop: 0.06 * up(t, 8) } })),
    // types a question on the phone; the answer comes back lit
    beat('text', 1, 4, (k, t) => k < 0.6
      ? { pose: { ...typing(t), head: 0.25 }, fx: { flare: 0.2 } }
      : { pose: { armL: 0.6, armR: 2.6, spreadR: 0.2, turn: -0.4, ears: 0.6 }, fx: { flare: 1 } }),
    // a little dance with the robot
    beat('dance', 2, 4, (_k, t) => ({
      pose: { armL: 1.5 + 1.1 * wave(t, 6), armR: 1.5 - 1.1 * wave(t, 6), spreadL: 0.4, spreadR: 0.4, lift: 0.12 * Math.abs(wave(t, 6)), spin: 0.5 * wave(t, 3), ears: 0.6 * up(t, 6) },
      fx: { flare: 0.7, hop: 0.07 * Math.abs(wave(t, 6)) } })),
  ],
  'price-search': [
    // holds a box up to the scanner
    beat('scan', 0, 3, (k) => ({
      pose: { armL: 1.5, armR: 1.5, spreadL: -0.25, spreadR: -0.25, lift: 0.1 * ease(0, 0.4, k) },
      fx: { flare: k > 0.4 ? 1 : 0 } })),
    // floats along the shelf flipping the price tags
    beat('tags', 1, 4, (_k, t) => ({
      pose: { armL: 2.1 + 0.3 * up(t, 5), armR: 2.1 + 0.3 * up(t + 0.6, 5), spreadL: 0.3 * wave(t, 5), spreadR: -0.3 * wave(t, 5), head: -0.2 },
      fx: { flare: 0.5 + 0.5 * up(t, 5) } })),
    // reads the report and gives it two thumbs up
    beat('report', 2, 3.5, (k, t) => k < 0.55
      ? { pose: { armL: 0.5, armR: 0.5, head: 0.15 + 0.1 * wave(t, 3), lean: 0.1 }, fx: { flare: 0.3 } }
      : { pose: { armL: 2.6, armR: 2.6, spreadL: 0.3, spreadR: 0.3, lift: 0.15 * bump(0.55, 0.95, k), ears: 0.8 }, fx: { flare: 1, hop: 0.04 } }),
  ],
  'erp-agents': [
    // high fives all round
    beat('fives', 0, 2.8, (k) => { const s = (k * 2) % 1; return {
      pose: { armR: 2.9, spreadR: 0.2, lift: s < 0.3 ? 0.25 * s / 0.3 : 0.25 * (1 - ease(0.3, 1, s)) },
      fx: { sparks: s > 0.25 && s < 0.45 ? 'confetti' : 'none', hop: s > 0.25 && s < 0.6 ? 0.08 : 0, flare: 0.5 } }; }),
    // works the console with the agents
    beat('console', 1, 4, (k, t) => ({
      pose: { ...typing(t), lean: 0.2, head: 0.2, turn: k > 0.7 ? -0.3 : 0 },
      fx: { flare: 0.3 + 0.7 * bump(0.6, 1, k) } })),
    // taps the rack's lights one by one, then salutes
    beat('rack', 2, 4, (k, t) => k < 0.7
      ? { pose: { armR: 1.6 + 0.25 * up(t, 8), spreadR: 0.15 * wave(t, 2), head: 0.1 }, fx: { flare: 0.4 + 0.6 * up(t, 8) } }
      : { pose: { armR: 2.4, spreadR: 0.9, head: -0.1, ears: 0.6 }, fx: { flare: 0.6 } }),
  ],
  'youth-hackathon': [
    // jumping for joy on the stage with both paws up, confetti
    beat('cheer', 0, 2.4, (k) => { const s = (k * 2) % 1; return {
      pose: { armL: 2.9, armR: 2.9, spreadL: 0.4, spreadR: 0.4, lift: 0.35 * Math.sin(Math.PI * s), ears: 0.5 },
      fx: { sparks: 'confetti', flare: 0.7, hop: 0.05 * Math.sin(Math.PI * s) } }; }),
    // helps a team: leans over their laptop, nodding
    beat('help', 1, 4, (k, t) => ({
      pose: { lean: 0.4, head: 0.3 + 0.1 * wave(t, 5), armR: 1.1 + 0.2 * up(t, 7), armL: 0.6, ears: k > 0.7 ? 0.8 : 0 },
      fx: { flare: 0.3 } })),
    // holds the trophy up high
    beat('trophy', 2, 4, (k, t) => ({
      pose: { armL: 2.9, armR: 2.9, spreadL: -0.2, spreadR: -0.2, lift: 0.15 + 0.05 * wave(t, 4), ears: 1, head: -0.15 },
      fx: { sparks: k > 0.4 ? 'confetti' : 'none', flare: 1 } })),
  ],
};

const PLAIN: Beat[] = [beat('plain', 0, 3, (_k, t) => ({ pose: { armR: 1.4 + 0.2 * wave(t, 2) }, fx: { flare: 0.6 } }))];

/** The fox's show at a project (a plain one for a project without its own). */
export function beatsOf(slug: string): Beat[] {
  return ACTS[slug] ?? PLAIN;
}

/** A beat t seconds after it started; a beat loops within its duration. */
export function beatAt(b: Beat, t: number): { pose: Pose; fx: Fx } {
  const k = ((t % b.duration) + b.duration) % b.duration / b.duration;
  return b.at(k, t);
}
