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

/** Where the crossed-out variants live: this browser only, a convenience. */
export interface Store { getItem(k: string): string | null; setItem(k: string, v: string): void }
const OUT_KEY = 'ifoxp-light-out';

export function loadOut(store: Store): Set<string> {
  try {
    return new Set(JSON.parse(store.getItem(OUT_KEY) ?? '[]') as string[]);
  } catch {
    return new Set();
  }
}

export function toggleOut(store: Store, key: string): Set<string> {
  const out = loadOut(store);
  if (out.has(key)) out.delete(key);
  else out.add(key);
  try {
    store.setItem(OUT_KEY, JSON.stringify([...out]));
  } catch {
    // no storage (private window, blocked site data): the marks last this page only
  }
  return out;
}

export function remaining(out: Set<string>): number {
  return MOODS.length * SUNS.length - [...out].filter((k) => /^(day|dusk|night)-\d+$/.test(k)).length;
}

const storage = (): Store => {
  try {
    return window.localStorage;
  } catch {
    const m = new Map<string, string>();
    return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => void m.set(k, v) };
  }
};

/**
 * The temporary picker: a grid of the twelve variants (moods by rows, sun
 * directions by columns). Each opens its bake; its cross strikes it out, so
 * the owner narrows twelve down to one.
 */
export function createLightPicker(root: HTMLElement, current: Light | null): HTMLElement {
  const store = storage();
  const panel = document.createElement('nav');
  panel.className = 'world-lightpicker';
  panel.setAttribute('aria-label', 'Вибір світла (тимчасово)');
  const head = document.createElement('p');
  const grid = document.createElement('div');
  grid.className = 'world-lightpicker-grid';
  panel.append(head, grid);

  const render = () => {
    const out = loadOut(store);
    const left = remaining(out);
    head.textContent = left === 1 ? 'Залишився один варіант' : `Світло: залишилось ${left} з 12`;
    grid.replaceChildren();
    grid.append(document.createElement('span'));
    for (const s of SUNS) {
      const h = document.createElement('span');
      h.textContent = `☀ ${s.label}`;
      grid.append(h);
    }
    for (const m of MOODS) {
      const rowHead = document.createElement('span');
      rowHead.textContent = m.label;
      grid.append(rowHead);
      for (const s of SUNS) {
        const key = `${m.mood}-${s.sun}`;
        const cell = document.createElement('span');
        cell.className = 'world-lightpicker-cell';
        if (out.has(key)) cell.classList.add('is-out');
        const a = document.createElement('a');
        a.href = lightHref(location.search, { mood: m.mood, sun: s.sun });
        a.textContent = 'дивитись';
        if (current && current.mood === m.mood && current.sun === s.sun) a.setAttribute('aria-current', 'true');
        const x = document.createElement('button');
        x.type = 'button';
        x.textContent = '✕';
        x.title = out.has(key) ? 'Повернути' : 'Викреслити';
        x.addEventListener('click', () => {
          toggleOut(store, key);
          render();
        });
        cell.append(a, x);
        grid.append(cell);
      }
    }
  };
  render();
  root.append(panel);
  return panel;
}
