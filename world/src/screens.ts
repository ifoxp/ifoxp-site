import {
  CanvasTexture, Color, DoubleSide, Mesh, MeshBasicMaterial, PlaneGeometry, SRGBColorSpace, type Object3D,
} from 'three';

/**
 * Live screens: text and graphics drawn in the browser onto a plane in front
 * of a baked screen, so they stay sharp on any display, can move, and can be
 * translated. Art marks each with an empty named screen_<island>_<content>,
 * scaled to the screen's width and height and facing -y (Blender).
 *
 * The figures on the board come from the owner's answers about his projects;
 * the text is a draft for him to review before release.
 */
export const TERMINAL = [
  '$ ssh home-server',
  'ifoxp · ubuntu · up 41 days',
  '$ docker compose up -d',
  '✓ admin-panel   ✓ bot   ✓ notify',
  '$ kermo connect --phone',
  'connected · 12 ms',
  '$ git push origin release',
  '✓ deployed · 0 errors',
];
const LINE_S = 0.9;
export const TERMINAL_CYCLE_S = TERMINAL.length * LINE_S + 4;

/** The terminal lines visible at time t: typed one by one, held, then again. */
export function screenLines(t: number): string[] {
  const p = ((t % TERMINAL_CYCLE_S) + TERMINAL_CYCLE_S) % TERMINAL_CYCLE_S;
  return TERMINAL.slice(0, Math.min(TERMINAL.length, 1 + Math.floor(p / LINE_S)));
}

type Draw = (g: CanvasRenderingContext2D, w: number, h: number, t: number) => void;
interface Screen { w: number; h: number; draw: Draw; animated: boolean; spin?: number; transparent?: boolean }

const MONO = 'ui-monospace, "JetBrains Mono", monospace';
const SANS = 'system-ui, sans-serif';

const BOARD_ROWS: [string, number, string][] = [
  ['Корпоративний ШІ-чат', 0.95, '≈600 користувачів'],
  ['Планування команди замість Jira', 0.7, '50 людей · 4 відділи'],
  ['Розрахунок ЛЕП + плагін AutoCAD', 0.55, '15 інженерів'],
  ['Генератор розрахунків', 0.85, '4 год → 2 хв'],
  ['Пошук цін у постачальників', 0.45, '300 позицій → Excel'],
];

export const SCREENS: Record<string, Screen> = {
  board: {
    w: 1024, h: 560, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#071219';
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#5fe8ff';
      g.font = `700 40px ${SANS}`;
      g.fillText('ДМИТРО ЧЕКАЛЮК · РОЗРОБНИК', 40, 66);
      g.fillStyle = '#7fa8b8';
      g.font = `500 26px ${SANS}`;
      g.fillText('Kness Group · енергетика · інженерія й ШІ-агенти', 40, 106);
      BOARD_ROWS.forEach(([label, fill, note], i) => {
        const y = 160 + i * 78;
        const grow = Math.min(1, Math.max(0, (t % 12) / 1.5 - i * 0.15));
        g.fillStyle = '#d8eef5';
        g.font = `600 26px ${SANS}`;
        g.fillText(label, 40, y);
        g.fillStyle = '#123040';
        g.fillRect(40, y + 14, 600, 22);
        g.fillStyle = fill > 0.8 ? '#3fe0a0' : fill > 0.6 ? '#5fe8ff' : '#ffc34a';
        g.fillRect(40, y + 14, 600 * fill * grow, 22);
        g.fillStyle = '#ffd28a';
        g.font = `600 26px ${MONO}`;
        g.fillText(note, 660, y + 34);
      });
    },
  },
  terminal: {
    w: 900, h: 520, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#04111a';
      g.fillRect(0, 0, w, h);
      g.font = `500 34px ${MONO}`;
      screenLines(t).forEach((line, i) => {
        g.fillStyle = line.startsWith('$') ? '#ffb24a' : line.startsWith('✓') ? '#5dff8a' : '#9fd8e8';
        g.fillText(line, 30, 60 + i * 56);
      });
      if (Math.floor(t * 2) % 2) {  // the cursor blinks
        g.fillStyle = '#ffb24a';
        g.fillRect(30, 60 + screenLines(t).length * 56 - 30, 18, 34);
      }
    },
  },
  phone: {
    w: 520, h: 1000, animated: false,
    draw(g, w, h) {
      g.fillStyle = '#06141c';
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#7ff6ff';
      g.font = `800 64px ${SANS}`;
      g.fillText('Kermo', 40, 110);
      g.fillStyle = '#5dff8a';
      g.font = `500 30px ${SANS}`;
      g.fillText('● ПК онлайн', 40, 165);
      const keys = ['Вимкнути', 'Гучність', 'Медіа', 'Екран', 'Файли', 'Команда'];
      keys.forEach((k, i) => {
        const x = 40 + (i % 2) * 230, y = 230 + Math.floor(i / 2) * 230;
        g.fillStyle = i === 0 ? '#ff6a4a' : '#ffb24a';
        g.beginPath();
        g.roundRect(x, y, 200, 200, 28);
        g.fill();
        g.fillStyle = '#081016';
        g.font = `700 32px ${SANS}`;
        g.fillText(k, x + 22, y + 120);
      });
    },
  },
  runes: {
    w: 1024, h: 1024, animated: false, spin: -0.15, transparent: true,
    draw(g, w, h) {
      g.clearRect(0, 0, w, h);
      g.translate(w / 2, h / 2);
      const glyphs = 'ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ';
      g.fillStyle = '#e9d6ff';
      g.font = `600 64px ${SANS}`;
      g.textAlign = 'center';
      for (let i = 0; i < glyphs.length; i++) {
        g.save();
        g.rotate((i / glyphs.length) * Math.PI * 2);
        g.fillText(glyphs[i], 0, -h * 0.43);
        g.restore();
      }
      g.strokeStyle = 'rgba(233,214,255,0.7)';
      g.lineWidth = 6;
      g.beginPath();
      g.arc(0, 0, h * 0.37, 0, Math.PI * 2);
      g.stroke();
      g.font = `800 58px ${SANS}`;
      g.fillStyle = '#ffd9a8';
      g.fillText('LEYFALL', 0, h * 0.33);
      g.setTransform(1, 0, 0, 1, 0, 0);
    },
  },
};

/** Puts a live screen on every screen_ empty; returns its per-frame update. */
export function createScreens(marks: { obj: Object3D; content: string }[]): { update(t: number): void } {
  if (typeof document === 'undefined') return { update() {} };
  const live: { screen: Screen; g: CanvasRenderingContext2D; tex: CanvasTexture; mesh: Mesh; last: number }[] = [];
  for (const { obj, content } of marks) {
    const screen = SCREENS[content];
    const canvas = document.createElement('canvas');
    const g = canvas.getContext('2d');
    if (!screen || !g) continue;
    canvas.width = screen.w;
    canvas.height = screen.h;
    screen.draw(g, screen.w, screen.h, 0);
    const tex = new CanvasTexture(canvas);
    tex.colorSpace = SRGBColorSpace;
    tex.anisotropy = 8;
    // a little above white, so a lit screen crosses the bloom threshold
    const mat = new MeshBasicMaterial({ map: tex, color: new Color(1.35, 1.35, 1.35), side: DoubleSide,
      transparent: !!screen.transparent, depthWrite: !screen.transparent, fog: false });
    const mesh = new Mesh(new PlaneGeometry(1, 1), mat);
    mesh.position.set(0, 0, 0.012);  // just in front of the baked screen
    obj.add(mesh);
    live.push({ screen, g, tex, mesh, last: 0 });
  }
  return {
    update(t) {
      for (const s of live) {
        if (s.screen.spin) s.mesh.rotation.z = t * s.screen.spin;
        if (!s.screen.animated || t - s.last < 0.2) continue;
        s.last = t;
        s.screen.draw(s.g, s.screen.w, s.screen.h, t);
        s.tex.needsUpdate = true;
      }
    },
  };
}
