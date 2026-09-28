#!/usr/bin/env node
/**
 * Renders the static site from one template plus per-locale key files.
 *
 * The rule that makes locales cheap: no display string lives in the
 * template. Adding a language means adding one file to src/i18n and nothing
 * else. The build refuses to produce output when a key is missing from a
 * locale, so a half-translated page cannot ship quietly.
 */

import { readFileSync, writeFileSync, mkdirSync, rmSync, copyFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = dirname(fileURLToPath(import.meta.url));
const SRC = join(ROOT, 'src');
const OUT = join(ROOT, 'dist');
const ORIGIN = 'https://ifoxp.top';

const read = (p) => readFileSync(p, 'utf8');
const readJson = (p) => JSON.parse(read(p));

/** Fails the build with a clear message rather than emitting a broken page. */
function fail(message) {
  console.error(`\nBuild failed: ${message}\n`);
  process.exit(1);
}

/** Escapes text bound for an HTML attribute or text node. */
function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// --- load -----------------------------------------------------------------

/**
 * Assets are published under a content hash. Cloudflare caches by URL, so an
 * asset whose bytes changed needs a different address — otherwise the edge
 * keeps serving the previous file for up to an hour after a deploy, which is
 * indistinguishable from the change never having worked.
 */
function fingerprint(name) {
  const body = read(join(SRC, 'assets', name));
  const hash = createHash('sha256').update(body).digest('hex').slice(0, 8);
  const dot = name.lastIndexOf('.');
  return { from: name, to: `${name.slice(0, dot)}.${hash}${name.slice(dot)}`, body };
}

/**
 * An unbalanced brace in CSS is the worst kind of bug: the browser reports
 * nothing, silently discards the rest of the block, and the damage only shows
 * up at one viewport width. This caught a @media that swallowed two thirds of
 * the stylesheet, so it runs before anything is published.
 */
function checkCss(name) {
  const css = read(join(SRC, 'assets', name));
  const stack = [];
  const lines = css.split('\n');
  lines.forEach((line, i) => {
    for (const ch of line) {
      if (ch === '{') stack.push(i + 1);
      else if (ch === '}') {
        if (!stack.length) fail(`${name}: stray closing brace at line ${i + 1}`);
        stack.pop();
      }
    }
  });
  if (stack.length) {
    fail(`${name}: unclosed block opened at line ${stack[0]} — the rest of the file is trapped inside it`);
  }
  // A custom property outside any selector is dropped along with its block.
  let depth = 0;
  lines.forEach((line, i) => {
    if (depth === 0 && /^\s*--[a-z0-9-]+\s*:/.test(line)) {
      fail(`${name}: custom property outside a selector at line ${i + 1}`);
    }
    depth += (line.match(/\{/g) || []).length - (line.match(/\}/g) || []).length;
  });
  // Every variable used must be declared somewhere.
  const used = new Set([...css.matchAll(/var\((--[a-z0-9-]+)/g)].map((m) => m[1]));
  const declared = new Set([...css.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
  const missing = [...used].filter((v) => !declared.has(v));
  if (missing.length) fail(`${name}: undeclared variables ${missing.join(', ')}`);
}

checkCss('style.css');

const assets = ['style.css', 'track.js', 'viz.js', 'demos.js'].map(fingerprint);
const assetMap = Object.fromEntries(assets.map((a) => [a.from, a.to]));

const template = read(join(SRC, 'template.html'));
const { projects } = readJson(join(SRC, 'data', 'projects.json'));
const { profiles } = readJson(join(SRC, 'data', 'profiles.json'));
const { notes } = readJson(join(SRC, 'data', 'notes.json'));
const { groups: skillGroups } = readJson(join(SRC, 'data', 'skills.json'));

const localeFiles = readdirSync(join(SRC, 'i18n')).filter((f) => f.endsWith('.json'));
if (localeFiles.length === 0) fail('no locale files found in src/i18n');

const locales = localeFiles.map((f) => {
  const data = readJson(join(SRC, 'i18n', f));
  if (!data.locale) fail(`${f} has no "locale" key`);
  return data;
});

// --- validate -------------------------------------------------------------

// Every locale must carry the same key set. Catching this here is the whole
// reason a translator can add a language without reading the template.
const keySets = locales.map((l) => new Set(Object.keys(l)));
const union = new Set(keySets.flatMap((s) => [...s]));
const missing = [];
locales.forEach((l, i) => {
  for (const k of union) {
    if (!keySets[i].has(k)) missing.push(`${l.locale}: missing "${k}"`);
  }
});
if (missing.length) fail(`locale key mismatch\n  ${missing.join('\n  ')}`);

// Each project needs a description in every locale.
for (const l of locales) {
  for (const p of projects) {
    const key = `projects.${p.id}.desc`;
    if (!l[key]) fail(`locale "${l.locale}" has no description for project "${p.id}" (expected key "${key}")`);
  }
  for (const n of notes) {
    if (n.group) {
      const key = `noteGroup.${n.group}`;
      if (!l[key]) fail(`locale "${l.locale}" is missing "${key}"`);
      continue;
    }
    for (const part of ['title', 'body']) {
      const key = `notes.${n.id}.${part}`;
      if (!l[key]) fail(`locale "${l.locale}" is missing "${key}"`);
    }
  }
}

// A sameAs URL that 404s weakens the whole Person block, so an account that
// does not exist yet is omitted rather than shipped as a placeholder.
const livedProfiles = profiles.filter((p) => {
  if (!p.url) return false;
  if (/[<>]/.test(p.url)) {
    fail(`profile "${p.key}" still holds a placeholder URL: ${p.url}`);
  }
  return true;
});
if (livedProfiles.length === 0) fail('no profile URLs set in src/data/profiles.json');

// Some handles have no canonical public profile page — Discord being the
// example. They belong in the contact row, but putting them in sameAs would
// assert an identity link at a URL that does not resolve.
const sameAsProfiles = livedProfiles.filter((p) => p.sameAs !== false);

// --- render ---------------------------------------------------------------

/**
 * Each project is a full-width band: an index number, the name, the stack,
 * the description, and a canvas showing the one mechanism that makes it
 * interesting. Bands alternate which side the visual sits on, so scrolling
 * has a rhythm instead of six identical rows.
 */
function renderBands(items, loc) {
  return items
    .map((p, i) => {
      const desc = esc(loc[`projects.${p.id}.desc`]);
      const title = p.url
        ? `<a href="${esc(p.url)}" rel="noopener">${esc(p.name)}<svg viewBox="0 0 12 12" width="11" height="11" aria-hidden="true"><path d="M3 9L9 3M9 3H4.5M9 3v4.5" stroke="currentColor" stroke-width="1.4" fill="none" stroke-linecap="round"/></svg></a>`
        : `${esc(p.name)}<span class="band-private">${esc(loc.privateLabel)}</span>`;
      const viz = p.viz
        ? `<div class="band-viz" aria-hidden="true"><canvas data-viz="${esc(p.viz)}"></canvas></div>`
        : '';
      // No regenerate button: the track loops on its own, so a control that
      // does the same thing only invites the question of what it does.
      const extra = '';
      const n = String(i + 1).padStart(2, '0');
      return [
        `    <article class="band${i % 2 ? ' band-alt' : ''}">`,
        '      <div class="band-inner">',
        '        <div class="band-text">',
        `          <span class="band-num">${n}</span>`,
        `          <h3 class="band-name">${title}</h3>`,
        `          <span class="band-stack">${esc(p.tag)}</span>`,
        `          <p class="band-desc">${desc}</p>${extra}`,
        '        </div>',
        `        ${viz}`,
        '      </div>',
        '    </article>',
      ].join('\n');
    })
    .join('\n');
}

/**
 * Notes render as native <details>. That keeps them keyboard-accessible and
 * findable by the browser's own search with no JavaScript, and it means the
 * section reads as a list of questions rather than sixteen paragraphs nobody
 * scrolls through. The body allows <code> from the locale files, so it is
 * inserted unescaped — these strings are ours, not user input.
 */
function renderNotes(loc) {
  return notes
    .map((n) => {
      // An entry carrying only a group renders a heading, which is what keeps
      // twenty disclosures from reading as one undifferentiated wall.
      if (n.group) {
        return `        <h3 class="note-group-head">${esc(loc['noteGroup.' + n.group])}</h3>`;
      }
      const title = esc(loc[`notes.${n.id}.title`]);
      const body = loc[`notes.${n.id}.body`];
      // The demo is decorative — the prose beside it already makes the point,
      // so it is hidden from assistive technology rather than described.
      const demo = n.demo
        ? `\n          <div class="note-demo" aria-hidden="true"><canvas data-demo="${esc(n.demo)}"></canvas></div>`
        : '';
      return [
        `        <details class="note" id="note-${esc(n.id)}">`,
        '          <summary>',
        `            <span class="note-title">${title}</span>`,
        `            <span class="note-tag">${esc(n.tag)}</span>`,
        '          </summary>',
        `          <p>${body}</p>${demo}`,
        '        </details>',
      ].join('\n');
    })
    .join('\n');
}

/**
 * Skills grouped with an honest level beside each, rather than a wall of
 * logos: a list of forty technologies says nothing, while "Python, daily,
 * RL and automation" is a claim someone can ask about.
 */
function renderSkills(loc) {
  return skillGroups
    .map((g) => {
      const items = g.items
        .map((it) => {
          const note = it.note && it.note[loc.locale] ? it.note[loc.locale] : '';
          return [
            '          <li class="skill">',
            `            <span class="skill-name">${esc(it.n)}</span>`,
            `            <span class="skill-level" data-lvl="${esc(it.lvl)}">${esc(loc['level.' + it.lvl])}</span>`,
            note ? `            <span class="skill-note">${esc(note)}</span>` : '',
            '          </li>',
          ].filter(Boolean).join('\n');
        })
        .join('\n');
      return [
        '      <div class="skill-group">',
        `        <h3 class="skill-head">${esc(loc['skills.' + g.id])}</h3>`,
        '        <ul class="skill-list">',
        items,
        '        </ul>',
        '      </div>',
      ].join('\n');
    })
    .join('\n');
}

function renderContact() {
  return livedProfiles
    .map(
      (p) =>
        `        <a href="${esc(p.url)}" rel="me noopener">${esc(p.label)}</a>`
    )
    .join('\n');
}

function renderHreflang(current) {
  const lines = locales.map(
    (l) =>
      `<link rel="alternate" hreflang="${l.locale}" href="${ORIGIN}/${l.locale}/">`
  );
  // x-default points at the English page rather than the root: the root is
  // now a 302 language chooser, and pointing hreflang at a redirect is what
  // Search Console objects to.
  lines.push(`<link rel="alternate" hreflang="x-default" href="${ORIGIN}/en/">`);
  return lines.join('\n');
}

function renderJsonLd(loc) {
  const other = locales.find((l) => l.locale !== loc.locale);
  const alternateNames = [loc.nameLatin, 'ifoxp', '@ifoxp'];
  if (other && other.nameFull && other.nameFull !== loc.nameFull) {
    alternateNames.unshift(other.nameFull);
  }

  return JSON.stringify(
    {
      '@context': 'https://schema.org',
      '@type': 'Person',
      name: loc.nameFull,
      alternateName: [...new Set(alternateNames)],
      url: `${ORIGIN}/${loc.locale}/`,
      jobTitle: loc.jobTitle,
      knowsLanguage: locales.map((l) => l.locale),
      knowsAbout: [
        'C#',
        'Python',
        'JavaScript',
        'Java',
        'Reinforcement learning',
        'Game development',
        'Self-hosted infrastructure',
      ],
      sameAs: sameAsProfiles.map((p) => p.url),
    },
    null,
    2
  );
}

function renderPage(loc) {
  const other = locales.find((l) => l.locale !== loc.locale) || loc;

  const values = {
    ...loc,
    canonical: `${ORIGIN}/${loc.locale}/`,
    ogLocale: loc.locale === 'uk' ? 'uk_UA' : 'en_US',
    otherLocale: other.locale,
    hreflang: renderHreflang(loc.locale),
    jsonld: renderJsonLd(loc),
    projectBands: renderBands(projects, loc),
    noteItems: renderNotes(loc),
    skillGroups: renderSkills(loc),
    contactLinks: renderContact(),
  };

  let html = template;
  for (const [from, to] of Object.entries(assetMap)) {
    html = html.split(`/${from}`).join(`/${to}`);
  }
  html = html.replace(/\{\{(\w+)\}\}/g, (match, key) => {
    if (!(key in values)) fail(`template uses {{${key}}}, which no locale or computed value provides`);
    return values[key];
  });

  // A stray placeholder means a silent hole in the page; refuse to ship it.
  const leftovers = html.match(/\{\{[^}]+\}\}/g);
  if (leftovers) fail(`unreplaced placeholders in ${loc.locale}: ${leftovers.join(', ')}`);

  return html;
}

/**
 * The root is a redirect shim, not a third copy of the page — a copy would
 * compete with both locales for the same content. It carries hreflang and a
 * real visible link so a crawler that runs no JavaScript still reaches both.
 */
function renderRoot() {
  const links = locales
    .map((l) => `<li><a href="/${l.locale}/" hreflang="${l.locale}">${esc(l.name)} — ${l.locale.toUpperCase()}</a></li>`)
    .join('\n    ');

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chekaliuk Dmytro (@ifoxp)</title>
<meta name="description" content="Portfolio of Chekaliuk Dmytro (@ifoxp), a C# and Python developer.">
${renderHreflang()}
<meta name="robots" content="noindex, follow">
<link rel="stylesheet" href="/style.css">
<script>
  // Progressive enhancement only: the links below work without this.
  (function () {
    try {
      var want = (navigator.language || 'en').toLowerCase().startsWith('uk') ? 'uk' : 'en';
      location.replace('/' + want + '/');
    } catch (e) {}
  })();
</script>
</head>
<body>
<div class="wrap">
  <h1 class="name">Chekaliuk<span class="soft">Dmytro</span></h1>
  <ul class="rows">
    ${links}
  </ul>
</div>
</body>
</html>
`;
}

function renderSitemap() {
  const entries = locales
    .map((l) => {
      const alts = locales
        .map(
          (a) =>
            `    <xhtml:link rel="alternate" hreflang="${a.locale}" href="${ORIGIN}/${a.locale}/"/>`
        )
        .join('\n');
      return `  <url>
    <loc>${ORIGIN}/${l.locale}/</loc>
${alts}
    <xhtml:link rel="alternate" hreflang="x-default" href="${ORIGIN}/en/"/>
  </url>`;
    })
    .join('\n');

  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
${entries}
</urlset>
`;
}

// --- write ----------------------------------------------------------------

rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

for (const loc of locales) {
  const dir = join(OUT, loc.locale);
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, 'index.html'), renderPage(loc));
}

writeFileSync(join(OUT, 'index.html'), renderRoot());
writeFileSync(join(OUT, 'sitemap.xml'), renderSitemap());
writeFileSync(
  join(OUT, 'robots.txt'),
  `User-agent: *\nAllow: /\n\nSitemap: ${ORIGIN}/sitemap.xml\n`
);
for (const a of assets) writeFileSync(join(OUT, a.to), a.body);
copyFileSync(join(SRC, 'assets', 'favicon.svg'), join(OUT, 'favicon.svg'));
copyFileSync(join(SRC, 'assets', 'viz.js'), join(OUT, 'viz.js'));

const built = locales.map((l) => l.locale).join(', ');
console.log(`Built ${locales.length} locale(s): ${built}`);
console.log(`Projects: ${projects.length}, notes: ${notes.filter((n) => !n.group).length}, profiles linked: ${livedProfiles.length}`);
if (livedProfiles.length < profiles.length) {
  const omitted = profiles.filter((p) => !p.url).map((p) => p.key).join(', ');
  console.log(`Omitted from sameAs (no URL yet): ${omitted}`);
}
