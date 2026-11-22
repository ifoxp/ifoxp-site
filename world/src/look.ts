/**
 * The world's look around the baked islands. The owner chose night from
 * twelve lighting variants (2026-11-22); the other moods stay here as the
 * record of what was compared, and to try again cheaply.
 */
export type Mood = 'day' | 'dusk' | 'night';
export const MOOD: Mood = 'night';

/** Sky gradient stops (top to bottom), haze colour, cloud tint and sun (or moon) glow per mood. */
export const LOOKS: Record<Mood, { sky: [number, string][]; haze: string; clouds: string; glow: [string, string] }> = {
  day: {
    sky: [[0, '#2f6fbf'], [0.38, '#7fb6e6'], [0.62, '#cfe6f3'], [1, '#eef2e6']],
    haze: '#cfe0ea',
    clouds: '#ffffff',
    glow: ['#fff3d6', '#ffffff'],
  },
  dusk: {
    sky: [[0, '#1d1b45'], [0.34, '#4a3572'], [0.56, '#b3607e'], [0.7, '#f0a35e'], [1, '#e6b08c']],
    haze: '#c98a8a',
    clouds: '#ffffff',
    glow: ['#ffb98a', '#fff1dc'],
  },
  night: {
    sky: [[0, '#05071a'], [0.4, '#10163a'], [0.68, '#252b5a'], [1, '#353766']],
    haze: '#262b52',
    clouds: '#5a5f96',
    glow: ['#3a4a8a', '#c9d6ff'],  // a pale moon
  },
};
