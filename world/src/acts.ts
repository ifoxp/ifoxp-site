/**
 * What the fox does at each project: a little looping scene of its own. An act
 * maps time (seconds since the fox landed) to a pose and to effects the island
 * plays around it. Poses are angles in radians on the fox's pivots
 * (art/scenes/islands/fox.py): arms swing forward with `armL`/`armR`
 * (0 hanging, PI/2 pointing ahead, PI straight up) and out with `spreadL`/`R`;
 * `lean` tips the body forward, `sit` lowers it onto a seat, `lift` raises it.
 */
export interface Pose {
  armL?: number; armR?: number; spreadL?: number; spreadR?: number;
  legs?: number; lean?: number; sit?: number; lift?: number;
  head?: number; turn?: number; jitter?: number; ears?: number;
}
export interface Fx {
  sparks?: 'magic' | 'shock' | 'confetti' | 'none';
  /** 0..1: how hard the project's glowing parts flare */
  flare?: number;
  /** metres the project's glowing parts hop */
  hop?: number;
  /** 0..1: a yellow-white flash at the fox (the shock) */
  flash?: number;
  /** a line the fox says, shown on the project's screen */
  say?: string;
}
export interface Act { duration: number; at(k: number, t: number): { pose: Pose; fx: Fx } }

const wave = (t: number, f: number) => Math.sin(t * f);
const ease = (a: number, b: number, k: number) => Math.min(1, Math.max(0, (k - a) / (b - a)));

const LINES = ['Лисичка: траса погоджена ✓', 'Лисичка: кошторис до п’ятниці', 'Лисичка: хто бере тендер?', 'Лисичка: записую рішення…'];

export const ACTS: Record<string, Act> = {
  // the AI core: paws up to the hologram, the core answers in full glow
  'ai-chat-platform': { duration: 4, at: (_k, t) => ({
    pose: { armL: 2.5, armR: 2.5, spreadL: 0.3, spreadR: 0.3, lift: 0.15 + 0.05 * wave(t, 3), head: -0.3 },
    fx: { sparks: 'magic', flare: 0.6 + 0.4 * wave(t, 4), hop: 0 } }) },
  // the task board: a paw swipes a card across, again and again
  'team-planning': { duration: 2.4, at: (k) => ({
    pose: { armR: 1.6, spreadR: -0.9 + 1.8 * ease(0.2, 0.7, k), armL: 0.3, lean: 0.15 },
    fx: { sparks: 'magic', flare: k > 0.6 && k < 0.8 ? 1 : 0.2 } }) },
  // the power line: it touches the wire, gets a jolt, tumbles back, shakes it off
  'power-line-tools': { duration: 4.5, at: (k, t) => {
    const reach = ease(0, 0.28, k), shock = k > 0.3 && k < 0.6, fall = ease(0.6, 0.72, k) * (1 - ease(0.85, 1, k));
    return {
      pose: shock
        ? { armL: 2.6, armR: 2.6, spreadL: 1.2, spreadR: 1.2, jitter: 0.25, ears: 1, legs: 0.6 * wave(t, 40) }
        : { armR: 2.2 * reach, lean: -0.9 * fall, lift: 0.2 * fall, ears: fall > 0 ? 0.6 : 0, head: 0.3 * fall },
      fx: shock ? { sparks: 'shock', flash: 0.6 + 0.4 * Math.abs(wave(t, 30)), flare: 1, hop: 0.05 } : { sparks: 'none', flash: 0 },
    };
  } },
  // the generator: it tosses papers into the hopper, the machine bounces and glows
  'calc-generator': { duration: 1.6, at: (k) => ({
    pose: { armR: k < 0.5 ? -0.8 + 3 * k : 0.7 + 2.2 * (1 - k), armL: 0.6, lean: 0.1 },
    fx: { sparks: 'magic', flare: k > 0.5 ? 0.8 : 0.1, hop: k > 0.55 && k < 0.8 ? 0.08 : 0 } }) },
  // the lab: it leans in to the microscope, the molecule spins in answer
  'research-assistant': { duration: 3, at: (_k, t) => ({
    pose: { lean: 0.6, head: 0.4 + 0.05 * wave(t, 2), armL: 1.0, armR: 1.0 + 0.2 * wave(t, 3) },
    fx: { sparks: 'magic', flare: 0.5 } }) },
  // the meeting table: it sits down and talks; its words land in the transcript
  'meeting-notes': { duration: 8, at: (k, t) => ({
    pose: { sit: 1, legs: -1.4, armL: 0.9 + 0.5 * Math.max(0, wave(t, 4)), armR: 0.9 + 0.5 * Math.max(0, wave(t + 1, 3.3)),
      head: 0.1 * wave(t, 6), spreadL: 0.3, spreadR: 0.3 },
    fx: { sparks: 'none', flare: 0.3, say: LINES[Math.floor(k * LINES.length) % LINES.length] } }) },
  // the company bot: it waves, the robot answers with a hop and a glow
  'company-bot': { duration: 2, at: (_k, t) => ({
    pose: { armL: 2.8, spreadL: 0.5 * wave(t, 10), armR: 0.4, head: 0.1 * wave(t, 5) },
    fx: { sparks: 'magic', flare: 0.6, hop: 0.06 * Math.max(0, wave(t, 8)) } }) },
  // the warehouse: it holds a box up to the scanner
  'price-search': { duration: 2.5, at: (k) => ({
    pose: { armL: 1.5, armR: 1.5, spreadL: -0.25, spreadR: -0.25, lift: 0.1 * ease(0, 0.4, k) },
    fx: { sparks: 'none', flare: k > 0.4 ? 1 : 0 } }) },
  // the ERP agents: high fives all round
  'erp-agents': { duration: 1.4, at: (k) => ({
    pose: { armR: 2.9, spreadR: 0.2, lift: k < 0.3 ? 0.25 * k / 0.3 : 0.25 * (1 - ease(0.3, 1, k)) },
    fx: { sparks: k > 0.25 && k < 0.45 ? 'confetti' : 'none', hop: k > 0.25 && k < 0.6 ? 0.08 : 0, flare: 0.5 } }) },
  // the hackathon: jumping for joy with both paws up, confetti
  'youth-hackathon': { duration: 1.2, at: (k) => ({
    pose: { armL: 2.9, armR: 2.9, spreadL: 0.4, spreadR: 0.4, lift: 0.35 * Math.sin(Math.PI * k), ears: 0.5 },
    fx: { sparks: 'confetti', flare: 0.7, hop: 0.05 * Math.sin(Math.PI * k) } }) },
};

const PLAIN: Act = { duration: 2.4, at: () => ({ pose: { armR: 1.6 }, fx: { sparks: 'magic', flare: 0.6 } }) };

/** The fox's act at a project, t seconds after it landed; acts loop. */
export function actAt(slug: string, t: number): { pose: Pose; fx: Fx } {
  const act = ACTS[slug] ?? PLAIN;
  const k = ((t % act.duration) + act.duration) % act.duration / act.duration;
  return act.at(k, t);
}
