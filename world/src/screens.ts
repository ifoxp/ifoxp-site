import {
  CanvasTexture, Color, DoubleSide, Mesh, MeshBasicMaterial, PlaneGeometry, SRGBColorSpace, Vector3, type Object3D,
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
interface Screen { w: number; h: number; draw: Draw; animated: boolean; spin?: number; transparent?: boolean; sharp?: number }

const MONO = 'ui-monospace, "JetBrains Mono", monospace';
const SANS = 'system-ui, sans-serif';

const BOARD_ROWS: [string, number, string][] = [
  ['Корпоративний ШІ-чат', 0.95, '≈600 користувачів'],
  ['Планування команди замість Jira', 0.7, '50 людей · 4 відділи'],
  ['Розрахунок ЛЕП + плагін AutoCAD', 0.55, '15 інженерів'],
  ['Генератор розрахунків', 0.85, '4 год → 2 хв'],
  ['Пошук цін у постачальників', 0.45, '300 позицій → Excel'],
];

const COLUMNS = ['Заплановано', 'В роботі', 'Готово'];
const CARDS = ['Траса ЛЕП-110', 'Звіт для ERP', 'Опора №14', 'Кошторис', 'Перевірка норм', 'Тендер', 'Профіль траси', 'Акт приймання'];

/** The fox's current line (meeting-notes act), drawn into the transcript. */
let foxLine: string | null = null;
export function setFoxLine(text: string | null): void {
  foxLine = text;
}

const lines = (g: CanvasRenderingContext2D, w: number, h: number, bg: string, rows: [string, string][], t: number, speed = 0) => {
  g.fillStyle = bg;
  g.fillRect(0, 0, w, h);
  const lh = 46;
  const off = speed ? (t * speed) % (rows.length * lh) : 0;
  g.font = `600 28px ${SANS}`;
  for (let k = 0; k < rows.length * 2; k++) {
    const [text, colour] = rows[k % rows.length];
    const y = 50 + k * lh - off;
    if (y < 20 || y > h + 20) continue;
    g.fillStyle = colour;
    g.fillText(text, 24, y);
  }
};

const bubble = (g: CanvasRenderingContext2D, x: number, y: number, w: number, text: string, mine: boolean) => {
  g.fillStyle = mine ? '#1f6f62' : '#20313d';
  g.beginPath();
  g.roundRect(x, y, w, 64, 18);
  g.fill();
  g.fillStyle = '#e8f1f5';
  g.font = `600 26px ${SANS}`;
  g.fillText(text, x + 18, y + 41);
};

export const SCREENS: Record<string, Screen> = {
  chat0: { get w() { return SCREENS.chat1.w; }, get h() { return SCREENS.chat1.h; }, animated: true,
    draw: (g, w, h, t) => SCREENS.chat1.draw(g, w, h, t + 2.3) },
  chat2: { get w() { return SCREENS.chat1.w; }, get h() { return SCREENS.chat1.h; }, animated: true,
    draw: (g, w, h, t) => SCREENS.chat1.draw(g, w, h, t + 4.6) },
  chat1: {
    w: 520, h: 680, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#07141c';
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#7ff6ff';
      g.font = `800 34px ${SANS}`;
      g.fillText('ШІ-чат', 24, 52);
      const msgs: [string, boolean][] = [['Зроби презентацію', false], ['Готово: 12 слайдів', true], ['Переклади договір', false],
        ['Переклад готовий ✓', true], ['Перевір норми', false], ['2 застарілі пункти', true]];
      const shown = 1 + (Math.floor(t / 1.5) % msgs.length);
      msgs.slice(0, shown).slice(-6).forEach(([m, mine], i) => bubble(g, mine ? 120 : 20, 90 + i * 92, 380, m, mine));
    },
  },
  bot: {
    w: 380, h: 680, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#07141c';
      g.fillRect(0, 0, w, h);
      const msgs: [string, boolean][] = [['Відпустка?', false], ['Подано ✓', true], ['Довідка 2-ПДФО', false], ['Надіслав', true]];
      const shown = 1 + (Math.floor(t / 1.8) % msgs.length);
      msgs.slice(0, shown).forEach(([m, mine], i) => bubble(g, mine ? 80 : 14, 40 + i * 92, 286, m, mine));
    },
  },
  transcript: {
    w: 900, h: 520, animated: true,
    draw(g, w, h, t) {
      lines(g, w, h, '#06121a', [['Олена: давайте по трасі', '#bfe9f2'], ['Ігор: опори до п’ятниці', '#bfe9f2'],
        ['✓ Рішення: погодити профіль', '#5dff8a'], ['→ Задача: кошторис — Ігор', '#ffc34a'], ['Марта: тендер у вівторок', '#bfe9f2']], t, 18);
      if (foxLine) {  // the fox is at the table: its line, highlighted, at the bottom
        g.fillStyle = 'rgba(240,138,58,0.25)';
        g.fillRect(0, h - 70, w, 70);
        g.fillStyle = '#ffb06a';
        g.font = `700 32px ${SANS}`;
        g.fillText(foxLine, 24, h - 24);
      }
    },
  },
  sheet: {
    w: 700, h: 460, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#f2f5f3';
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#1f7a4d';
      g.fillRect(0, 0, w, 48);
      g.fillStyle = '#fff';
      g.font = `700 24px ${SANS}`;
      g.fillText('Позиція        Ціна        Постачальник', 16, 33);
      const rows = Math.min(8, 1 + Math.floor((t % 10) / 0.8));
      g.font = `500 22px ${MONO}`;
      for (let r = 0; r < rows; r++) {
        g.fillStyle = r % 2 ? '#e3ebe6' : '#f2f5f3';
        g.fillRect(0, 48 + r * 50, w, 50);
        g.fillStyle = '#18332a';
        g.fillText(`Кабель ${70 + r * 5}мм²     ${(1200 + r * 137).toLocaleString('uk')} ₴     №${r + 1}`, 16, 82 + r * 50);
      }
    },
  },
  erp: {
    w: 1000, h: 360, animated: true,
    draw(g, w, h, t) {
      lines(g, w, h, '#06131b', [['Аналітик · звіт по закупівлях — готово', '#5dff8a'], ['Бухгалтерія · звірка рахунків — в роботі', '#ffc34a'],
        ['HR · заявки на відпустку — 3 нові', '#7ff6ff'], ['Аналітик · прогноз — готово', '#5dff8a']], t, 14);
    },
  },
  hack: {
    w: 1100, h: 270, animated: true,
    draw(g, w, h, t) {
      const grd = g.createLinearGradient(0, 0, w, 0);
      grd.addColorStop(0, '#3b1d6e');
      grd.addColorStop(1, '#0f5a6b');
      g.fillStyle = grd;
      g.fillRect(0, 0, w, h);
      g.fillStyle = '#fff';
      g.font = `900 92px ${SANS}`;
      g.fillText('ХАКАТОН · ШІ', 40, 130);
      g.fillStyle = Math.floor(t * 2) % 2 ? '#ffd28a' : '#7ff6ff';
      g.font = `700 40px ${SANS}`;
      g.fillText('для молоді · 2026', 44, 205);
    },
  },
  tasks: {
    w: 1024, h: 440, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#06131b';
      g.fillRect(0, 0, w, h);
      const colW = w / 3;
      COLUMNS.forEach((c, i) => {
        g.fillStyle = '#0d2633';
        g.fillRect(i * colW + 10, 54, colW - 20, h - 64);
        g.fillStyle = '#7fd8e8';
        g.font = `700 28px ${SANS}`;
        g.fillText(c, i * colW + 24, 40);
      });
      // every 3 s one card moves a column to the right; the board loops
      const step = Math.floor(t / 3);
      CARDS.forEach((card, k) => {
        const col = Math.min(2, Math.max(0, Math.floor((step - k * 1.3) / 2) % 4));
        const row = k % 4;
        const x = col * colW + 22, y = 70 + row * 88;
        g.fillStyle = col === 2 ? '#1d4a3a' : col === 1 ? '#3a3a1d' : '#1b3442';
        g.fillRect(x, y, colW - 44, 72);
        g.fillStyle = col === 2 ? '#5dff8a' : col === 1 ? '#ffc34a' : '#5fe8ff';
        g.fillRect(x, y, 6, 72);
        g.fillStyle = '#e8f1f5';
        g.font = `600 24px ${SANS}`;
        g.fillText(card, x + 18, y + 44);
      });
    },
  },
  profile: {
    w: 1024, h: 620, animated: true,
    draw(g, w, h, t) {
      g.fillStyle = '#04121a';
      g.fillRect(0, 0, w, h);
      g.strokeStyle = 'rgba(95,232,255,0.12)';
      g.lineWidth = 1;
      for (let x = 0; x < w; x += 64) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); }
      for (let y = 0; y < h; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
      // the ground profile, drawn left to right over 6 s, then held
      const p = Math.min(1, (t % 10) / 6);
      const ground = (x: number) => h * 0.78 - 60 * Math.sin(x / 160) - 30 * Math.sin(x / 57 + 1);
      g.strokeStyle = '#c9a678';
      g.lineWidth = 4;
      g.beginPath();
      for (let x = 0; x <= w * p; x += 8) (x ? g.lineTo(x, ground(x)) : g.moveTo(x, ground(x)));
      g.stroke();
      // pylons and the sagging wire between them
      const towers = [60, 300, 560, 800, 980];
      g.strokeStyle = '#7ff6ff';
      g.lineWidth = 3;
      towers.forEach((x) => {
        if (x > w * p) return;
        g.beginPath();
        g.moveTo(x, ground(x));
        g.lineTo(x, ground(x) - 170);
        g.stroke();
      });
      g.strokeStyle = '#ffb24a';
      for (let i = 0; i < towers.length - 1; i++) {
        const a = towers[i], b = towers[i + 1];
        if (b > w * p) break;
        const ya = ground(a) - 160, yb = ground(b) - 160, sag = 46;
        g.beginPath();
        for (let k = 0; k <= 20; k++) {
          const u = k / 20;
          const x = a + (b - a) * u, y = ya + (yb - ya) * u + sag * 4 * u * (1 - u);
          k ? g.lineTo(x, y) : g.moveTo(x, y);
        }
        g.stroke();
      }
      g.fillStyle = '#9fd8e8';
      g.font = `600 26px ${MONO}`;
      g.fillText(`провисання: ${(4.6 + Math.sin(t) * 0.05).toFixed(2)} м`, 24, 44);
    },
  },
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
    w: 1024, h: 1024, animated: false, spin: -0.15, transparent: true, sharp: 1,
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
      g.setTransform(1, 0, 0, 1, 0, 0);
    },
  },
};

/** Puts a live screen on every screen_ empty; returns its per-frame update. */
export function createScreens(marks: { obj: Object3D; content: string }[], opts: { sharp?: number } = {}): { update(t: number): void } {
  if (typeof document === 'undefined') return { update() {} };
  const live: { screen: Screen; g: CanvasRenderingContext2D; tex: CanvasTexture; mesh: Mesh; last: number; seen: boolean; near: boolean; k: number }[] = [];
  const paint = (s: { screen: Screen; g: CanvasRenderingContext2D; k: number }, t: number) => {
    s.g.setTransform(s.k, 0, 0, s.k, 0, 0);  // drawn in screen units, at k canvas pixels each
    s.screen.draw(s.g, s.screen.w, s.screen.h, t);
  };
  for (const { obj, content } of marks) {
    const screen = SCREENS[content];
    const canvas = document.createElement('canvas');
    const g = canvas.getContext('2d');
    if (!screen || !g) continue;
    // more pixels where the camera stands close, so the text stays crisp
    const k = screen.sharp ?? opts.sharp ?? 1;
    canvas.width = screen.w * k;
    canvas.height = screen.h * k;
    const tex = new CanvasTexture(canvas);
    tex.colorSpace = SRGBColorSpace;
    tex.anisotropy = 8;
    // just under the bloom's reach: a halo round every letter blurred the text
    const mat = new MeshBasicMaterial({ map: tex, color: new Color(1, 1, 1), side: DoubleSide,
      transparent: !!screen.transparent, depthWrite: !screen.transparent, fog: false });
    const mesh = new Mesh(new PlaneGeometry(1, 1), mat);
    mesh.position.set(0, 0, 0.012);  // just in front of the baked screen
    obj.add(mesh);
    const entry = { screen, g, tex, mesh, last: 0, seen: false, near: false, k };
    paint(entry, 0);
    // texture uploads are the cost: a screen redraws often only while it is in view and near the camera
    const at = new Vector3();
    mesh.onBeforeRender = (_r, _s, camera) => {
      entry.seen = true;
      entry.near = camera.position.distanceTo(mesh.getWorldPosition(at)) < 9;
    };
    live.push(entry);
  }
  return {
    update(t) {
      for (const s of live) {
        if (s.screen.spin) s.mesh.rotation.z = t * s.screen.spin;
        if (!s.screen.animated || t - s.last < (!s.seen ? 3 : s.near ? 0.2 : 1)) continue;
        s.last = t;
        s.seen = false;
        paint(s, t);
        s.tex.needsUpdate = true;
      }
    },
  };
}
