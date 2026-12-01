# Site handoff: the ifoxp.top «Midgard film» — for the design chat

Written 2026-11-28 by the world/render session. Read this first, then `STATUS.md` (the world session's log, its
newest entries at the bottom).

## 0. Who and how

- **The owner** is Dmytro Chekaliuk (Дмитро Чекалюк). This is his personal portfolio site, ifoxp.top. He is a
  developer who builds AI agents and engineering tools for Kness Group (energy), and in his own time finishes hard
  things: old games in the browser, encrypted messaging, mods.
- **Language:** talk to him in clean literary Ukrainian, never Russian or surzhyk, even if he types that way.
  Code, commits and agent prompts stay in English.
- **Telegram:** the global `~/.claude/CLAUDE.md` rules apply. Summaries go only to Telegram via
  `/home/ifoxp/admin/scripts/tg-notify.sh`, closed questions as buttons, and the watcher
  `~/.claude/tg-watch.sh` runs in the background. Never print the notify URL or key.
- **Critic gate:** show the owner visual work only once a critic agent scores it 7/10 or more against the brief and
  his references.
- **Version history:** review pages keep every earlier version and never overwrite.

## 1. Where everything is

| What | Where |
|---|---|
| Repo folder | `/home/ifoxp/my-projects/ifoxp-site`, branch `site-fire-fox` |
| Archive | The old site (branch `master`, still live) and the 3D islands (branch `redesign-3d-islands`): files in `AllInfoProjects/Архів/`. |
| World log | `STATUS.md` (repo root) |
| Blender scene scripts | `spikes/north/*.py`. The world session owns them; don't edit them. |
| Current page (design starts here) | `spikes/site/index.html` + `spikes/site/f900.jpg` (copy of the live page, version 9) |
| Older page source | `spikes/blockout/` (index.html + the flight clips *.mp4 of the cube blockout) |
| Live prototype page | https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 «Макет Мідгарду» (private) |
| Project texts | `content/projects/*.md`: 10 Kness projects, front matter + Ukrainian and English text |
| Owner's raw project info (private, never publish) | `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/` |
| Rendered frames for review | PC `pc-render`: `G:\Claude\кадри` (= `/mnt/g/Claude/кадри`) |

Notes on the private folder:
- `Топ проєктів для портфоліо.md` ranks all 46 projects and proposes three stories.
- `Мої проекти/` and `Робочі проекти/` hold the per-project data, links and screenshots.
- `Відповіді власника.md` has the owner's answers.
- `gow/` and `Реф/` are private reference images. Look at them, never copy them into the repo or onto a page.

The older production site lives in this repo: `src/template.html`, `build.mjs`, `Dockerfile`, `nginx.conf`. It goes
out through a Cloudflare tunnel (see `CLOUDFLARE-SETUP.md`). Its `STYLE.md` («Smoked slate») is the **previous**
direction. The film page below supersedes its look; keep only its spirit: typography carries the personality, and
the page must not look like a "programmer's site".

## 2. The idea

A scroll-driven film through **our own** snowy Norse world in the spirit of God of War (2018). Never the game's
places, characters, symbols or shots; the same quality and mood.

**The flight.** The visitor lands on the main menu: frame 900, a high vista over the whole map at sunset. A 30 s
intro flight (900 frames, 30 fps) leads there:
- the hut and the forest;
- over the gorge and in through the tower's window;
- out of its west door onto the broken bridge;
- a dive to the river, along the rough river and through a rock tunnel;
- the climb to the summit view.

**The stations.** Scrolling then flies the camera from station to station. At each stop a glass panel rises with
that chapter's content.

| # | id | Place in the world | Chapter |
|---|---|---|---|
| 1 | `summit` | the summit vista (frame 900) | Hero: name, one line, three numbers, buttons |
| 2 | `stones` | rune stones by the way to the bridge | World I: AI in business (Kness Group) |
| 3 | `tower` | the tower-forge | World II: systems (browser games via x86→WASM, Kermo, Silica, server panel) |
| 4 | `falls` | ruins by the two-tier waterfall | World III: games and creative work |
| 5 | `portal` | the portal (lies as fallen planks until the visitor arrives; then it assembles) | About me + how the site is made |
| 6 | `house` | the hut | CV and contacts |

The rune stones and the portal are **asleep** in frame 900. They wake with an animation when the visitor scrolls
to them.

## 3. The page as it is (`spikes/site/index.html`)

**The film layer.**
- `.film` is fixed under everything and holds two `<video>`s.
- `intro.mp4` plays once. It is still the old **cube blockout**; the real flight isn't rendered yet.
- Then flights between stations play from clips `<from>-<to>.mp4` (also blockout).
- A far jump cross-fades instead of flying every leg.

**Frame 900.**
- At the summit the real rendered `f900.jpg` (2560x1440) fades in over the blockout (`html.at-summit .still`).
- `object-position: 50% 30%` keeps the sky on wide screens.

**Controls.**
- **«Сховати текст»** (bottom left) toggles `html.clean`, which hides the panel, header, dots and badge to show
  the whole frame.
- **«Режим правок»** is a review tool for the intro. It shows the timecode, steps frames, marks a segment and
  copies a line for the chat.

**Look today.**
- Dark glass panels over the film.
- Fonts: Cormorant for headings (carved serif), Onest for the body, Noto Sans Runic for the rune line.
- Gold `#ffc46b` and ember `#ff8a3d` accents.
- Station dots on the right.

## 4. What the world session will deliver (ask it; don't render yourself)

- **Frame 900 stills:** 2560x1440. The owner wants the menu frame sharp.
- **The flight and the station-to-station clips:** Full HD, rendered later once the world is filled.
- **A seamlessly looping «living» frame 900:** the river flows, the boils churn, all periods divide the loop.
  Meant to ship as WebM + MP4 video (autoplay, muted, loop, playsinline) with the still as poster, 4–8 s,
  ~1–4 MB. A 2 s river test already loops.
- **Render passes on request:** depth (Z), normals, object or region masks for any frame. These make the
  mouse-reactive world possible: depth parallax, cursor-as-light relighting in one WebGL shader over the still.
- **Station stills** with their own light. Light and atmosphere can differ per shot: an effect can be on in the
  flight and off in the menu.

## 5. The owner's design brief for you: «Жива типографіка» (kinetic, living type)

His words, condensed:
- The world must **react to the visitor**. The wheel drives the film (scroll = the camera moves).
- The **mouse** gives reactions: on the text first, and in the world.

Ideas already proposed to him (he hasn't picked yet):
1. **Type that leans to the cursor.** Weight and width swell in a wave as the cursor passes, like a torch
   lighting carved letters. This needs a variable serif with Cyrillic; Cormorant isn't variable.
2. **Headings assembled from runes.** On reaching a station a word first shows as runes, then each letter turns
   into Cyrillic (the same motif as the stones and the portal waking).
3. **Frost and warmth.** Idle text lies under a faint frost; under the cursor it thaws and warms to gold. Sparks
   fly off the buttons, like our fires.
4. **The frame reacts to the mouse.** Depth parallax: near firs shift more than far mountains. A soft light
   follows the cursor and lights snow and rock by their shape.
5. **The wheel scrubs the flight frame by frame**, Apple-product-page style, stopping at stations.

Technical rules:
- **CSS first:** variable fonts, `@property`, scroll-driven animations, view transitions. JavaScript only for
  shaders and particles. Keep the page light.
- Respect `prefers-reduced-motion`. On phones a poster or still is fine.

Open questions for the owner:
- Who is the main visitor: an employer or recruiter, a client, or fellow developers?
- Which languages: Ukrainian only, or Ukrainian + English with a switch? The project texts have both.
- Which of ideas 1–5 to build first.

## 6. Content you can use

- **Station texts:** already in `spikes/site/index.html`, in Ukrainian, with real numbers (≈600 users of the agent
  platform, 4 h → 2 min per calculation volume, ≈50 people moved off Jira, 617 games, Kermo 57k lines…).
- **Kness projects:** `content/projects/*.md`, ten of them. The front matter carries `tier`
  (headline / …), `order`, `period`, `stack`, `links`, `title.uk/en` and `summary.uk/en`; the body has both
  languages.
- **The other stations:** take the facts from `AllInfoProjects/Мої проекти/*` and `Робочі проекти/*`, following
  the three-story advice in `Топ проєктів для портфоліо.md`. Never publish that folder's raw files or private
  images.

### The owner's info folder: read it yourself

Everything is under `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/`. It sits in the repo folder (git-ignored): read it,
never edit it or commit it anywhere. It is private: use the facts in your own words, and never put its raw files,
CV, photo or private images on a page.

| Path | What is there |
|---|---|
| `…/AllInfoProjects/Для рецюме/` | The owner's CV (`Рез_ЧекалюкДмитро.pdf` / `.docx`, `ЧекалюкДмитро.pdf`) and a photo (`photo_2026-07-07_07-50-10.jpg`). Source for the house station (CV, contacts) and the hero line. Ask before using the photo. |
| `…/AllInfoProjects/Мої проекти/` | 25 personal projects, one folder each: `<Name>/<Name>.md` (description, stack, numbers, links) + `media/` (screenshots, clips). E.g. Kermo, Leyfall, NFSU-Browser, Silica, LightOFF, Ads-Slayer, ai_racing, Game jams. Feeds the tower (systems) and the falls (games). |
| `…/AllInfoProjects/Робочі проекти/` | 21 work projects (Kness Group, energy). `_overview.md` is the table of all of them (type, stack, period, his share, weight). Each folder: `<name>/<name>.md`, already written without the company's clients, addresses or code, so it is safe for a public portfolio. Only `hackathon-2026` is public on GitHub. Feeds the stones (AI in business). |
| `…/AllInfoProjects/Топ проєктів для портфоліо.md` | All 46 projects ranked "will it interest HR and a tech lead", and the advice: tell three stories, not 46 cards (the systems engineer who ships hard things; the AI engineer in real business; the game/creative maker). Read this first. |
| `…/AllInfoProjects/Відповіді власника.md` | The owner's answers to questions about himself and the site. |
| `…/AllInfoProjects/Чого бракувало/` | Short videos made for the portfolio (`README.md` lists what is recorded: ai_racing clips; Leyfall and NFSU-Browser in progress; NFC-Console and Kermo to film). |
| `…/AllInfoProjects/порівняння/` | Before/after renders of each Kness project's earlier 3D island (another agent's work). Background only. |
| `…/AllInfoProjects/Промт моїх проектів.txt`, `Промт робочих проектів.txt` | The prompts the project descriptions were written from (the format they follow). |
| `…/AllInfoProjects/gow/`, `…/AllInfoProjects/Реф/` | Private visual references (God of War art, river photos). Look only, never copy. |

The ten Kness projects are also already distilled into `content/projects/*.md` in this repo (both languages).

## 7. How to work without stepping on each other

- **You own the page's design and text:** `spikes/site/` (and later `src/` when it moves to production). Keep your
  own log in `docs/DESIGN-STATUS.md`.
- **The world session owns** `spikes/north/`, `STATUS.md`, the renders and the PC. If you need a frame, a pass or a
  loop, ask the owner to pass the request on.
- **Publishing:** don't republish the existing artifact while the world session still updates its `f900.jpg`.
  Make your own artifact for design rounds (copy the films and frames into it with the Artifact tool's
  `{artifact, path}` file references), and keep every earlier version on the page.
- **Commits** go on `site-fire-fox`, end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, and only
  touch your files.
