/**
 * How much the world draws. The starting tier comes from detect-gpu, but
 * Apple hides GPU names, so the measured frame rate has the last word.
 * Tier 0 is the poster and the HTML, with no 3D at all.
 */
export type Tier = 0 | 1 | 2 | 3;

export function initialTier(gpu: { tier: number; isMobile: boolean; type?: string } | null, reducedMotion: boolean): Tier {
  if (!gpu || reducedMotion) return 0;
  // a desktop GPU newer than detect-gpu's tables comes back as a fallback tier 1;
  // start it at the top and let the FPS governor (whose ceiling this is) step down
  if (!gpu.isMobile && gpu.type === 'FALLBACK') return 3;
  const t = Math.max(0, Math.min(3, Math.round(gpu.tier))) as Tier;
  return gpu.isMobile ? (Math.min(t, 2) as Tier) : t;
}

/** `?tier=N` forces a tier: previews, screenshots on a software renderer, debugging. */
export function tierOverride(search: string): Tier | null {
  const v = new URLSearchParams(search).get('tier');
  if (v === null || !/^[0-3]$/.test(v)) return null;
  return Number(v) as Tier;
}

const WINDOW_S = 2;
const SLOW_FPS = 30;
const GOOD_FPS = 55;
const GOOD_FOR_S = 10;
const MIN_GAP_S = 5;

export class FpsGovernor {
  private tier: Tier;
  private readonly ceiling: Tier;
  private window: number[] = [];
  private windowSum = 0;
  private goodFor = 0;
  private now = 0;
  private lastChange = -Infinity;

  constructor(tier: Tier) {
    this.tier = tier;
    this.ceiling = tier;
  }

  sample(dtSeconds: number): Tier {
    this.now += dtSeconds;
    this.window.push(dtSeconds);
    this.windowSum += dtSeconds;
    while (this.windowSum - this.window[0] >= WINDOW_S) this.windowSum -= this.window.shift()!;
    this.goodFor = dtSeconds < 1 / GOOD_FPS ? this.goodFor + dtSeconds : 0;

    const canChange = this.now - this.lastChange >= MIN_GAP_S;
    const full = this.windowSum >= WINDOW_S;
    const fps = this.window.length / this.windowSum;
    if (canChange && full && fps < SLOW_FPS && this.tier > 1) {
      this.change((this.tier - 1) as Tier);
    } else if (canChange && this.goodFor >= GOOD_FOR_S && this.tier < this.ceiling) {
      this.change((this.tier + 1) as Tier);
    }
    return this.tier;
  }

  private change(t: Tier): void {
    this.tier = t;
    this.lastChange = this.now;
    this.window = [];
    this.windowSum = 0;
    this.goodFor = 0;
  }
}

export interface Settings {
  dpr: number;
  bloom: boolean;
  sparks: number;
  clouds: number;
  /** grass tufts on the Games island's lawns */
  grass: number;
  fireflies: number;
}

export function settingsFor(tier: Tier): Settings {
  switch (tier) {
    case 0: return { dpr: 1, bloom: false, sparks: 0, clouds: 0, grass: 0, fireflies: 0 };
    case 1: return { dpr: 1, bloom: false, sparks: 24, clouds: 28, grass: 0, fireflies: 16 };
    case 2: return { dpr: 1.5, bloom: true, sparks: 48, clouds: 56, grass: 5000, fireflies: 32 };
    case 3: return { dpr: 2, bloom: true, sparks: 96, clouds: 90, grass: 9000, fireflies: 56 };
  }
}
