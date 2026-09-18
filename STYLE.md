# STYLE.md — ifoxp.top

The single source of truth for how this site looks. Anyone writing code here —
human or model — follows this file. Deviating from it needs a reason stated in
the commit message.

Direction: **Smoked slate** — oversized type on a desaturated blue-grey ground,
with a warm copper accent. Chosen from a set of candidates on 2026-09-18.

## The one-paragraph brief

This is a personal site for a developer, and it deliberately does **not** look
like a "programming site". No terminal green, no monospace headings, no
blueprint grids, no code-editor chrome. Typography carries the personality;
the fact that the owner writes code is communicated by the words and the
projects, not by costume. Type is the primary interface material: the name is
set large, everything else is quiet around it.

## Why this palette, and its one risk

Slate greys dominate tech product design right now, so a slate site risks
reading as generic. Two things keep this one from that:

1. **The accent is copper, not blue or teal.** Slate palettes almost always
   reach for a cool accent. A warm one against cool neutrals is the single
   most identity-carrying decision in this design — do not swap it for blue.
2. **Scale does the work.** The name is set at up to 7rem. Recognition comes
   from the typographic proportion, not from the background colour.

If a future change makes the site feel generic, check these two first.

## Colour tokens

Define every colour as a token on `:root`. Never hardcode a hex in a component
rule. Both themes are first-class; the dark theme is the primary design.

```css
:root {
  /* light theme — complete palette, defined on bare :root */
  --ink:     #f4f2ee;  /* page ground */
  --surface: #fffdf9;  /* raised surface: cards, bars */
  --head:    #161a21;  /* headings */
  --fg:      #22262e;  /* body text */
  --body:    #4a515c;  /* project descriptions, secondary prose */
  --soft:    #5c636f;  /* de-emphasised half of the H1 */
  --label:   #5f6672;  /* small uppercase labels */
  --accent:  #8a5a34;  /* copper — tags, active states */
  --line:    #c6c1b6;  /* dividers */
  --border:  #c4c0b7;  /* control borders */
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --ink:     #1c2028;
    --surface: #22262f;
    --head:    #e9ecef;
    --fg:      #dfe2e6;
    --body:    #a8afba;
    --soft:    #8c94a1;
    --label:   #909aa6;
    --accent:  #cf9463;
    --line:    #3a4250;
    --border:  #454d5c;
  }
}

:root[data-theme="dark"] {
  --ink:     #1c2028;
  --surface: #22262f;
  --head:    #e9ecef;
  --fg:      #dfe2e6;
  --body:    #a8afba;
  --soft:    #8c94a1;
  --label:   #909aa6;
  --accent:  #cf9463;
  --line:    #3a4250;
  --border:  #454d5c;
}
```

Three theme states exist, not two: an explicit choice stamps
`data-theme="dark"` or `data-theme="light"` on the root; the default "system"
setting stamps **nothing**, and only `prefers-color-scheme` separates light
from dark there. That is why the bare `:root` block must hold a complete
palette and the media query must be guarded with `:not([data-theme="light"])`.
`body` must set `background: var(--ink)` explicitly.

### Verified contrast (WCAG 2.1 AA)

Every pair below was computed, not estimated. Re-run the check after changing
any token.

| Element | Dark | Light | Required |
|---|---|---|---|
| Heading on ground | 13.76:1 | 15.60:1 | 3.0 (large) |
| Body text on ground | 12.56:1 | 13.56:1 | 4.5 |
| Project description | 7.39:1 | 7.16:1 | 4.5 |
| Small labels | 5.72:1 | 5.17:1 | 4.5 |
| Copper accent | 6.27:1 | 5.23:1 | 4.5 |
| Text on card surface | 6.86:1 | 7.88:1 | 4.5 |
| Dividers | 1.61:1 | 1.60:1 | 1.5 (non-text) |

Three of these were failures in the first draft (`#7c838f` labels at 4.27:1,
`#2d323c` dividers at 1.27:1, and the light-theme dividers at 1.32:1). They
are fixed above — do not revert those values.

## Typography

| Role | Face | Weight | Notes |
|---|---|---|---|
| Display (name, section headings) | Archivo | 800 | `letter-spacing: -0.045em`, `line-height: 0.88` |
| De-emphasised half of H1 | Archivo | 400 | colour `--soft`, own line |
| Project titles | Archivo | 700 | `letter-spacing: -0.025em` |
| Body and descriptions | Inter | 400 | `line-height: 1.7` |
| Small labels | Inter | 400 | `0.68rem`, `letter-spacing: 0.2em`, uppercase |

Load both from Google Fonts with `display=swap` and a real fallback stack:
`Archivo, system-ui, sans-serif` / `Inter, system-ui, sans-serif`.

**No monospace anywhere in the chrome.** Monospace is allowed only inside an
actual code sample, should one ever appear.

### Scale

The H1 is the one loud element on the page:

```css
h1 { font-size: clamp(2.6rem, 11vw, 7rem); }
```

Running text stays near 56–60 characters per line (`max-width: 56ch` on
descriptions). Give headings `text-wrap: balance`.

## Layout

- Content column: `max-width: 1120px`, centred.
- Side gutter: at least 16px at every width. Set it once on one wrapper, and
  give that wrapper vertical padding with `padding-block`, never a `padding`
  shorthand that would zero the sides.
- Section rhythm: `display: flex; flex-direction: column; gap: clamp(30px, 4.5vw, 50px)`.
  Space sections with `gap`, not per-element margins.
- **The offset lede.** The paragraph under the H1 sits in the right half of a
  12-column grid (`grid-column: 5 / 13`), which breaks the centred-everything
  symmetry. Below 640px it becomes `1 / 13`. This asymmetry is deliberate and
  is part of the design's identity.
- **Projects are rows, not cards.** A horizontal rule above each, title and
  tag on one baseline, description wrapping to a full-width line beneath. Do
  not convert them into a grid of boxes — the row treatment is what keeps the
  page editorial rather than templated.

## Motion

Almost none, on purpose. Excess motion is the most common failure mode in
portfolio sites and reads as unserious.

- Permitted: colour and border transitions on hover/focus, up to 150ms.
- Not permitted: scroll-triggered reveals, parallax, kinetic text, anything
  that starts at `opacity: 0` and waits for an observer. The page must be
  fully readable in its first rendered frame.
- Honour `prefers-reduced-motion: reduce`.

## Accessibility floor

- Every interactive element has a visible focus state: a 2px `--accent`
  outline with 2px offset. Never remove outlines without replacing them.
- Contrast stays at AA (the table above). New colours get computed, not eyeballed.
- One `<h1>` per page; heading levels descend without skipping.
- Interactive targets are at least 44×44px on touch.
- Images carry real `alt` text; decorative ones get `alt=""`.

## Content rules that affect the design

- **Six projects maximum on the front page**, curated rather than complete.
  The GitHub account holds 21 repositories; showing all of them signals no
  judgement. Link out for the rest.
- Each project reads: name, one line of what it is, the language tag. No
  invented metrics, no fake testimonials.
- The contact row never exposes a raw `mailto:` — it gets harvested. Use the
  profile links (GitHub, Telegram, LinkedIn, Instagram).
- Copy is written in plain language, active voice. Sections that are not yet
  filled say so honestly ("Розділ наповнюється") rather than showing
  placeholder boxes.

## Internationalisation

Two locales, `uk` and `en`, held as separate key files (`i18n/uk.json`,
`i18n/en.json`). Never hardcode display strings in templates — every visible
string is a key lookup, so adding a third locale means adding one file.

Both locales carry the name in their own script, and both are stated on the
site for entity resolution:

- `uk`: **Чекалюк Дмитро Ігорович**
- `en`: **Chekaliuk Dmytro**

These exact spellings must be identical everywhere they appear, on-site and
off-site. Inconsistent spellings are the main reason search engines fail to
merge a person's profiles into one entity.

## Hard noes

Reject these even if they are individually fashionable:

- Terminal/IDE aesthetics, monospace headings, blinking cursors, fake shell prompts
- Purple-to-blue gradient heroes, glassmorphism, neon glows
- Emoji as section markers
- A `100vh` hero that pushes content out of the first frame
- Cards with a uniform radius and shadow stamped on every block
- Cool-coloured accents replacing the copper
- Any heavy dependency — this site ships as static HTML/CSS with minimal JS
