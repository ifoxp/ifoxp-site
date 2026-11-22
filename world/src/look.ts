/**
 * Lighting variants, for the owner to choose the world's light: a mood (day,
 * dusk, night) and the direction the sun comes from. Each variant is its own
 * bake (art/scenes/overview.py --mood --sun), so switching loads another
 * scene. Temporary: once a light is chosen it becomes the default bake and
 * the picker goes.
 */
export type Mood = 'day' | 'dusk' | 'night';
export interface Light { mood: Mood; sun: number }

/** Sun azimuths baked, degrees from +x (Blender); the camera looks from -y. */
export const SUNS: { sun: number; label: string }[] = [
  { sun: 135, label: 'ззаду справа' },
  { sun: 45, label: 'ззаду зліва' },
  { sun: 225, label: 'спереду зліва' },
  { sun: 315, label: 'спереду справа' },
];
export const MOODS: { mood: Mood; label: string }[] = [
  { mood: 'day', label: 'День' },
  { mood: 'dusk', label: 'Сутінки' },
  { mood: 'night', label: 'Ніч' },
];

/** Sky gradient stops (top to bottom), haze colour and cloud tint per mood. */
export const LOOKS: Record<Mood, { sky: [number, string][]; haze: string; clouds: string }> = {
  day: {
    sky: [[0, '#2f6fbf'], [0.38, '#7fb6e6'], [0.62, '#cfe6f3'], [1, '#eef2e6']],
    haze: '#cfe0ea',
    clouds: '#ffffff',
  },
  dusk: {
    sky: [[0, '#1d1b45'], [0.34, '#4a3572'], [0.56, '#b3607e'], [0.7, '#f0a35e'], [1, '#e6b08c']],
    haze: '#c98a8a',
    clouds: '#ffffff',
  },
  night: {
    sky: [[0, '#05071a'], [0.4, '#10163a'], [0.68, '#252b5a'], [1, '#353766']],
    haze: '#262b52',
    clouds: '#5a5f96',
  },
};

export function parseLight(search: string): Light | null {
  const m = new URLSearchParams(search).get('light')?.match(/^(day|dusk|night)-(\d+)$/);
  if (!m) return null;
  const sun = Number(m[2]);
  return SUNS.some((s) => s.sun === sun) ? { mood: m[1] as Mood, sun } : null;
}

export function sceneUrlFor(base: string, light: Light): string {
  return base.replace(/overview(?=\.)/, `overview-${light.mood}-${light.sun}`);
}

export function lightHref(search: string, light: Light): string {
  const q = new URLSearchParams(search);
  q.set('light', `${light.mood}-${light.sun}`);
  return `?${q.toString()}`;
}

/** The temporary picker: two rows of links, the current light marked. */
export function createLightPicker(root: HTMLElement, current: Light | null): HTMLElement {
  const panel = document.createElement('nav');
  panel.className = 'world-lightpicker';
  panel.setAttribute('aria-label', 'Вибір світла (тимчасово)');
  const row = (items: { text: string; light: Light; on: boolean }[]) => {
    const div = document.createElement('div');
    for (const it of items) {
      const a = document.createElement('a');
      a.href = lightHref(location.search, it.light);
      a.textContent = it.text;
      if (it.on) a.setAttribute('aria-current', 'true');
      div.append(a);
    }
    panel.append(div);
  };
  const cur = current ?? { mood: 'dusk' as Mood, sun: 135 };
  row(MOODS.map((m) => ({ text: m.label, light: { mood: m.mood, sun: cur.sun }, on: !!current && m.mood === cur.mood })));
  row(SUNS.map((s) => ({ text: `☀ ${s.label}`, light: { mood: cur.mood, sun: s.sun }, on: !!current && s.sun === cur.sun })));
  root.append(panel);
  return panel;
}
