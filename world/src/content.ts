/**
 * Project texts: one Markdown file per project in content/projects, bundled
 * at build time. Front matter is `key: value` lines (lists as `[a, b]`,
 * per-language fields as `title.uk`); the body has a `# uk` and a `# en`
 * part. No YAML library: the format is ours and this small.
 */
export type Lang = 'uk' | 'en';
export type ContentIsland = 'systems' | 'ai' | 'games';

export interface Project {
  slug: string;
  island: ContentIsland;
  tier: 'headline' | 'secondary';
  order: number;
  kind: string;
  period: string;
  stack: string[];
  links: string[];
  metrics: Record<Lang, string[]>;
  text: Record<Lang, { title: string; summary: string; role: string; body: string }>;
}

const LANGS: Lang[] = ['uk', 'en'];

export function parseProject(md: string): Project {
  const m = md.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!m) throw new Error('project file: no front matter');
  const meta = new Map<string, string>();
  for (const line of m[1].split('\n')) {
    const i = line.indexOf(':');
    if (i > 0) meta.set(line.slice(0, i).trim(), line.slice(i + 1).trim());
  }
  const need = (key: string): string => {
    const v = meta.get(key);
    if (v === undefined || v === '') throw new Error(`project file: missing ${key}`);
    return v;
  };
  const list = (key: string): string[] => {
    const v = meta.get(key) ?? '[]';
    const inner = v.replace(/^\[/, '').replace(/\]$/, '').trim();
    return inner ? inner.split(',').map((s) => s.trim()).filter(Boolean) : [];
  };
  const slug = need('slug');
  const bodies: Record<Lang, string> = { uk: '', en: '' };
  const parts = m[2].split(/^# (uk|en)\s*$/m);
  for (let i = 1; i < parts.length; i += 2) bodies[parts[i] as Lang] = parts[i + 1]?.trim() ?? '';
  const text = {} as Project['text'];
  const metrics = {} as Project['metrics'];
  for (const lang of LANGS) {
    text[lang] = {
      title: need(`title.${lang}`),
      summary: need(`summary.${lang}`),
      role: meta.get(`role.${lang}`) ?? '',
      body: bodies[lang],
    };
    metrics[lang] = list(`metrics.${lang}`);
  }
  return {
    slug,
    island: need('island') as ContentIsland,
    tier: need('tier') === 'secondary' ? 'secondary' : 'headline',
    order: Number(meta.get('order') ?? 0),
    kind: meta.get('kind') ?? '',
    period: meta.get('period') ?? '',
    stack: list('stack'),
    links: list('links'),
    metrics,
    text,
  };
}

const FILES = import.meta.glob('../../content/projects/*.md', { query: '?raw', import: 'default', eager: true }) as
  Record<string, string>;

export function allProjects(): Project[] {
  return Object.values(FILES).map(parseProject);
}

/** An island's projects: headline before secondary, each by order. */
export function projectsOf(island: ContentIsland, from: Project[] = allProjects()): Project[] {
  return from
    .filter((p) => p.island === island)
    .sort((a, b) => (a.tier === b.tier ? a.order - b.order : a.tier === 'headline' ? -1 : 1));
}
