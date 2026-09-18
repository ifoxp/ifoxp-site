# ifoxp.top — design spec

Date: 2026-09-18
Status: approved, ready for implementation planning

## Problem

Searching Google for `ifoxp` returns nothing belonging to Dmytro Chekaliuk.
The GitHub account `github.com/ifoxp` exists with 21 repositories, but a web
search for the string surfaces only unrelated `ifox` results — Bluetooth
speakers, a Visual FoxPro library, a chemotherapy regimen. Google treats
`ifoxp` as a probable misspelling of `ifox` because nothing authoritative
claims the string.

The domain `ifoxp.top` currently serves nothing at its apex (verified: the
DNS records resolve to Cloudflare, but the origin returns no response). Two
subdomains are already live on the same account: `random.ifoxp.top` and
`p.ifoxp.top`.

The goal is a portfolio and biography site at the apex that, over time, makes
`ifoxp` and `Chekaliuk Dmytro` resolve to this person in search.

**The honest constraint:** a site alone will not fix this. A new domain with
no inbound links ranks for nothing. What works is the site *plus* the
off-site signals described in the SEO section — those are not optional
polish, they are half the deliverable.

## Who this is for

Dmytro Chekaliuk (Чекалюк Дмитро Ігорович), a master's student through early
2028 who also works as an employed developer. Visitors are likely to be:

1. Someone who received the handle `@ifoxp` and wants to know who that is
2. A recruiter or collaborator who has the name and wants to verify the work
3. Someone who found a project and followed it back to its author

All three want the same first screen: who this is, what they build, how to
reach them.

## Scope

**In scope:** a single-page bilingual site with sections for the biography,
selected projects, and a hobby area for 3D work; full on-page SEO; the
deployment to the existing Docker + Cloudflare Tunnel setup; and the
off-site SEO plan.

**Deliberately out of scope for this iteration:** a blog (it demands ongoing
writing that master's study plus a job does not leave room for), per-project
case study pages (the structure permits adding them later without rework), a
CMS, analytics, comments, and a contact form. The architecture must not
foreclose the first two.

## Visual design

Fully specified in `STYLE.md` at the repository root, which is the source of
truth and takes precedence over anything restated here. Summary: the
"Smoked slate" direction — oversized Archivo display type on a desaturated
blue-grey ground (`#1c2028`) with a warm copper accent (`#cf9463`), Inter for
body text, projects as rows rather than cards, near-zero motion. Every colour
pair was verified against WCAG 2.1 AA in both themes.

The direction was chosen from fifteen candidates across three rounds. The
first round failed because it translated "programmer" literally into terminal
and blueprint aesthetics — costume rather than design. The accepted direction
communicates the profession through words and projects, not chrome.

## Architecture

### Build

A Node script (`build.mjs`, no dependencies) renders static HTML from a
template plus per-locale key files. It runs at image build time; the
container serves only static output.

```
src/
  template.html      # one template, {{key}} placeholders
  i18n/
    uk.json          # Ukrainian strings
    en.json          # English strings
  data/
    projects.json    # locale-independent facts: repo, language, links
    profiles.json    # the sameAs profile URLs, in one place
  assets/
    style.css        # tokens from STYLE.md
build.mjs            # template + locale -> dist/
dist/                # generated, gitignored
  index.html         # redirect shim
  uk/index.html
  en/index.html
  sitemap.xml
  robots.txt
  style.css
```

**Why a hand-written script rather than a framework:** the whole site is two
pages of static text. A generator would add a dependency tree to maintain for
years in exchange for features this site does not use. The script is small
enough to read in one sitting and will not break when something upstream
changes.

**The rule that makes locales cheap:** no display string may be written in
`template.html`. Every visible string is a `{{key}}` lookup. Adding a third
locale means adding one JSON file and one line to the locale list — nothing
else. A build-time check fails the build when a key exists in one locale file
but not another, so a missed translation cannot ship silently.

### Routing

| URL | Serves |
|---|---|
| `ifoxp.top/` | Redirect shim, dispatches by `Accept-Language` |
| `ifoxp.top/uk/` | Ukrainian, indexed |
| `ifoxp.top/en/` | English, indexed |
| `www.ifoxp.top/*` | 301 to the apex |

Both locales live at their own indexable URL; this is what lets each rank on
its own terms. The root is a shim, not a third copy, so no duplicate content
competes with either locale.

The shim must not be a JavaScript-only redirect: it carries
`<link rel="alternate" hreflang>` tags and a visible link to both locales so
a crawler that does not execute the script still reaches both.

Each locale page carries a reciprocal set:

```html
<link rel="alternate" hreflang="uk" href="https://ifoxp.top/uk/">
<link rel="alternate" hreflang="en" href="https://ifoxp.top/en/">
<link rel="alternate" hreflang="x-default" href="https://ifoxp.top/">
<link rel="canonical" href="https://ifoxp.top/uk/">
```

`hreflang` must be reciprocal or Google ignores it: if `/uk/` names `/en/`,
then `/en/` must name `/uk/` back.

### Deployment

Mirrors the pattern already proven by `page-host` and `random-site`: a
container serving the static build, plus a `cloudflared` sidecar holding the
tunnel token, on an internal bridge network with nothing published on the
host. Both services `restart: unless-stopped` so the site survives a reboot
untouched.

The tunnel maps `ifoxp.top` and `www.ifoxp.top` to `http://app:8080`. This is
a third tunnel alongside the existing two, each with its own token, matching
how the other two projects are already arranged.

**No Cloudflare Access on either hostname.** The panel-guarding pattern from
`page-host` does not apply here — this site is public by design, and an
Access policy would make it unindexable.

**Caching.** The zone's Browser Cache TTL is already set to "Respect Existing
Headers" (done for `page-host`), which neutralises the trap where the zone
setting overrides the origin's `Cache-Control` and serves stale assets for
hours after a deploy. The origin sets long-lived caching for the fingerprinted
stylesheet and short-lived for HTML.

## On-page SEO

### Structured data

Each locale page carries one JSON-LD `Person` block. This is the mechanism by
which a search engine merges scattered accounts into a single entity, and it
is the highest-leverage markup on the site.

```json
{
  "@context": "https://schema.org",
  "@type": "Person",
  "name": "Чекалюк Дмитро Ігорович",
  "alternateName": ["Chekaliuk Dmytro", "ifoxp", "@ifoxp"],
  "url": "https://ifoxp.top/",
  "jobTitle": "Software Developer",
  "knowsLanguage": ["uk", "en"],
  "knowsAbout": ["C#", "Python", "Game development", "Procedural generation"],
  "sameAs": [
    "https://github.com/ifoxp",
    "https://t.me/<telegram-handle>",
    "https://www.linkedin.com/in/<linkedin-slug>/",
    "https://www.instagram.com/<instagram-handle>/"
  ]
}
```

The three angle-bracketed values are the one open input this spec needs: the
owner must supply the exact Telegram, LinkedIn and Instagram URLs before
launch. They are held in `src/data/profiles.json` so they appear in exactly
one place, and the build fails if any is still a placeholder. An account that
does not exist yet is omitted from `sameAs` entirely rather than shipped as a
dead link.

The `en` page carries the same block with `name` set to `Chekaliuk Dmytro`
and the Cyrillic spelling moved into `alternateName`. Both spellings appear
on both pages so either query can resolve.

`sameAs` is the entity-resolution key: it asserts that these accounts are the
same person. The links must be exact and live — a 404 in `sameAs` weakens the
whole block.

### Per-page metadata

- `<title>`: `Чекалюк Дмитро (@ifoxp) — розробник` / `Chekaliuk Dmytro (@ifoxp) — Developer`.
  Both the name and the handle appear, because both are target queries.
- `<meta name="description">`: one sentence, distinct per locale, containing
  the handle and the name naturally.
- Open Graph and Twitter card tags, so a shared link renders with a title and
  description rather than a bare URL.
- `<html lang="uk">` / `<html lang="en">`.
- One `<h1>` per page carrying the name.

### Crawl files

`robots.txt` allows everything and names the sitemap. `sitemap.xml` lists
both locale URLs with `<xhtml:link rel="alternate" hreflang>` entries, which
is how a sitemap expresses language pairing.

### Performance

Static HTML, one stylesheet, two web font families, no framework and no
client-side rendering. Fonts load with `display=swap` and a real fallback
stack. The target is a page that is fully readable in its first rendered
frame — no scroll-triggered reveals, nothing parked at `opacity: 0`. Mobile
matters disproportionately here: most first visits arrive on a phone.

## Off-site SEO

This section is not secondary. The site is the destination; these are what
make Google aware it exists and that the string `ifoxp` denotes a person.

**Ordered by leverage:**

1. **GitHub profile README.** Create the repository `ifoxp/ifoxp` with a
   `README.md`. GitHub renders it on the profile page, and GitHub is a domain
   Google crawls constantly. It must state the full name in both scripts and
   link to `ifoxp.top`. This is the single fastest way to make the handle and
   the name co-occur on a trusted domain.

2. **The `Website` field on every profile.** GitHub, LinkedIn, Instagram,
   Telegram bio. Cheap, and it gives the domain its first inbound links.

3. **Google Search Console.** Verify the domain, submit the sitemap, and
   request indexing of both locale URLs directly. Without this, a brand-new
   domain with no backlinks may wait weeks to be discovered.

4. **Bing Webmaster Tools.** Same submission. Bing also feeds DuckDuckGo and
   ChatGPT search, so it covers more surface than its market share suggests.

5. **LinkedIn under the exact name `Chekaliuk Dmytro`.** LinkedIn profiles
   rank strongly for personal names and will likely outrank a new domain for
   the name query in the short term — which is fine, because it links to the
   site. This should be created early; it works faster than the domain will.

6. **Repository descriptions and pinned selection.** The six pinned
   repositories are what a visitor sees first. Each needs a one-line
   description. Repositories with no description signal abandonment.

**Consistency requirement.** Every surface must spell the name identically:
`Чекалюк Дмитро Ігорович` in Ukrainian contexts, `Chekaliuk Dmytro` in
English ones, `ifoxp` as the handle everywhere. Inconsistent spelling is the
most common reason search engines fail to merge profiles into one entity.

**Expected timeline.** Indexing within days of a Search Console submission.
Ranking for `ifoxp` within weeks — the string has no real competitor, only
the `ifox` correction to overcome. Ranking for `Chekaliuk Dmytro` is slower
and depends mostly on LinkedIn and GitHub, not on the site.

## Content

The owner has no written material yet, so copy is drafted during
implementation rather than imported. Requirements:

- **Bio:** three to five sentences. Studying for a master's through early
  2028, working as a developer, C# and Python, drawn to game development and
  procedural generation. Written in the first person, plainly.
- **Projects:** six maximum, curated from the 21 repositories. Each gets a
  name, one line of what it is, and a language tag. Starting set: SpaceRog,
  TrollChess, Procedural-generation, RL_Farm_Bot, Magika, UkraineGameDev.
- **Hobby:** the 3D section ships as a structure with an honest "being filled
  in" note rather than placeholder boxes. No decision is needed yet on
  gallery versus interactive viewer; the section is a list of items, and
  either renderer can fill it later.
- **Contact:** profile links only. No raw `mailto:` — it gets harvested
  within days.

No invented metrics, no fabricated testimonials, no claimed experience that
does not exist.

## Testing

- **Build:** rendering both locales produces no unreplaced `{{key}}`
  placeholders, and every key present in one locale file exists in the other.
- **Markup:** JSON-LD validates against Schema.org's `Person`; `hreflang`
  references are reciprocal; exactly one `<h1>` per page; every `sameAs` URL
  returns 200.
- **Accessibility:** contrast ratios match the table in `STYLE.md`; every
  interactive element has a visible focus state; the page is navigable by
  keyboard alone.
- **Responsive:** no horizontal scrolling at 400px width; the offset lede
  collapses to full width below 640px.
- **Deploy:** the site answers at both locale URLs over HTTPS; `www`
  redirects; the root shim dispatches correctly; a container restart loses
  nothing. Verification must bypass the Cloudflare edge cache, or a stale
  copy will mask the real state.

## Risks

**The palette is fashionable.** Slate greys dominate current tech design, so
the site risks reading as generic. Mitigated by the warm copper accent and
the typographic scale, both recorded in `STYLE.md` as decisions not to
reverse.

**Ranking is not guaranteed by shipping.** If the off-site steps are skipped,
the site will be indexed and still invisible. The section above is ordered by
leverage for that reason.

**Empty sections age badly.** The 3D area ships honest about being
unfinished. If it stays unfinished for months, it should be removed rather
than left as a permanent placeholder.

**LinkedIn does not exist yet.** It is listed in `sameAs` but must be created
before launch, or that entry is a dead link that weakens the structured data.
Either create it first or omit the entry until it exists.
