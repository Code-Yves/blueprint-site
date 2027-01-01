# Blueprint site — DESIGN.md

Extracted from `src/styles.css` (which builds to `site/assets/styles.css`) and the page HTML on `main`. It records the live site's tokens so future changes stay consistent without proposing a redesign.

Read this before building or editing any Blueprint page. Use only the values below. A value that is not listed needs review before it is used. Do not import SupplementScore, Dashboard or Material tokens into this site.

The stylesheet opens with: "Direction A — editorial minimal. 8px spacing scale. One content edge. Body text at least 16px."

## Design system pairing

Primary: Apple Human Interface Guidelines for hierarchy, alignment, grouping and whitespace, plus Material 3 window size classes for responsive checks.

- Material 3 widths: compact below 600px, medium 600–839px, expanded 840–1199px, large 1200–1599px, extra-large 1600px and up. Margins: 16px on compact, 24px from medium up.
- The site already follows that margin pattern: `--edge` is 24px, and 16px at `max-width: 700px`.
- The site's own breakpoints stay as they are. Do not move them to 600 or 840 just to match Material. Use the Material classes as extra review widths.
- Phone and web tap targets stay at least 44x44px. The site already does this for nav links, buttons, mail links and carousel controls.
- Apple HIG: one clear hierarchy per page, aligned shared edges, related items grouped, controls distinct from content.

## Site guardrails

- Top nav stays 5 items (Home, Services, Gallery, Project Recovery, Contact); new pages link contextually rather than adding nav items or a footer link row.
- No decorative pills or icons, and no roof trusses in the CTA or footer architectural art.
- Copy rules enforced by the repo check: first-person "I", plain wording, no semicolons, no em/en dashes, and no hyphens in visible copy on checked pages.
- Keep the `.skip` link and `@media (prefers-reduced-motion: reduce)`.

## Color

| Token | Value | Use |
| --- | --- | --- |
| `--cream` | `#F5F0E6` | Page background, header background |
| `--ink` | `#1A1A1A` | Primary text |
| `--muted` | `#5C574E` | Secondary text, leads, footer |
| `--teal` | `#1E3A8A` | Brand royal blue, despite the token name. Links, buttons, eyebrows, rules, stars |
| `--teal-dark` | `#172554` | Link and button hover |
| `--rule` | `#D4CBB8` | Hairline borders and dividers |
| White | `#fff` | Text on blue, ghost-button hover, button text |
| Image placeholder | `#e4ddd0` | Behind photos before they load |
| Gallery band `--band` | `#0d0e10` | Dark gallery background |
| Gallery text | `#f2eee6` | Gallery band text |
| Gallery tile | `#17181b` | Tile background |
| Gallery kicker / lead | `#b9b3a8` / `#c9c3b8` | On the dark band |
| Gallery location on small tiles | `#e6e1d7` | Below 699px |
| Carousel and lightbox controls | `#111` background, `#fff` icon | |
| Lightbox backdrop | `rgba(0, 0, 0, 0.85)` | |
| Cream-on-blue text / rules | `rgba(245, 240, 230, 0.92)` / `0.7` | Text and dividers on blue surfaces |
| Borders on blue | `rgba(255, 255, 255, 0.2)` | Dividers and outlines on blue bands |
| Dark gallery borders | `rgba(255, 255, 255, 0.04 / 0.07 / 0.13)` | Tile and band hairlines on dark surfaces |
| Caption gradients | `rgba(26, 26, 26, 0 → 0.9)` and `rgba(6, 7, 9, 0 → 0.62 / 0.86)` | Bottom scrims behind photo captions |

The brand color is royal blue `#1E3A8A`. Do not rename `--teal` without a planned change; it is used throughout. Use only the translucent overlays above rather than inventing new ones.

## Typography

- Headings: `"Libre Baskerville", Georgia, serif`. Files: 400 and 700.
- Body and UI: `"Source Sans 3", "Helvetica Neue", Arial, sans-serif`. Files: 400, 600 and 700.
- Body: 18px, line height 1.55.
- Weights in use: 400, 600, 700.

| Element | Size | Line height | Weight / face |
| --- | --- | --- | --- |
| Home hero h1 | `clamp(40px, 6vw, 72px)`; `clamp(32px, 10vw, 44px)` at ≤860px; 28px at ≤400px | 1.08 | 700 serif, max 14ch |
| Project hero h1 | `clamp(36px, 5vw, 56px)`; `clamp(30px, 8.4vw, 40px)` at ≤860px | 1.15 | serif |
| Recovery hero h1 | `clamp(34px, 4.6vw, 56px)` | | serif |
| Section title | `clamp(28px, 3.5vw, 40px)` | 1.15 | serif |
| CTA band h2 | `clamp(28px, 3vw, 40px)`; 24px at ≤400px | 1.2 | serif |
| Work card h2 | `clamp(26px, 3vw, 36px)`; paired cards `clamp(26px, 2.5vw, 32px)` | 1.2 | serif |
| Service h2 | 24px; 22px at ≤699px | 1.3 | serif |
| Track card h3, limits h3 | 22px | 1.4 | serif |
| FAQ h3, takeover step h3 | 20px; `.takeover-steps h3` 18px at ≤699px | 1.4 | serif |
| Hero lead | 20px | | muted sans |
| Hero audience | `clamp(20px, 2.2vw, 24px)` | 1.4 | 600 |
| Step numbers | 28px; 22px on takeover steps at ≤699px | | serif, blue |
| Body, prose, reviews | 18px | 1.55 | sans |
| Takeover steps body (`.takeover-steps p`) | 17px; 16px at ≤699px | | sans |
| Nav, buttons, footer, card meta | 16px; phone nav 13px uppercase, letter spacing 0.06em | | nav and buttons 600 |
| Eyebrow, kicker, project meta | 13px, uppercase, letter spacing 0.12em | | 700, blue |
| Gallery captions | 13px; feature tile 14px; 12px at ≤699px; 13px at ≤419px | 1.3 | 400 |

A few existing one-off sizes in CSS (15, 17, 19, 21, 23px) stay where they are; do not spread them to new components.

Line heights in use: 1.08, 1.15, 1.2, 1.3, 1.4, 1.5, 1.55.

Line breaks: headings use `text-wrap: balance`; paragraphs, list items, blockquotes, captions and the footer id use `text-wrap: pretty`.

Reading widths: prose 62ch, section intro 52ch, hero lead 62ch, CTA text 48ch, FAQ list 760px.

## Spacing

8px scale, as tokens:

| Token | Value |
| --- | --- |
| `--space-1` | 8px |
| `--space-2` | 16px |
| `--space-3` | 24px |
| `--space-4` | 32px |
| `--space-5` | 48px |
| `--space-6` | 64px |
| `--space-7` | 96px |

Page edge: `--edge: 24px`, and 16px at `max-width: 700px`.

Existing values outside the token list, already on the site. Keep them; do not spread them to new places:

- Gallery mosaic gutter `--gutter: 4px`.
- Nav gap 8px. On the phone nav row, gap is 16px from 390px and 8px below 390px so five uppercase labels stay on one line.
- Contact photo grid gap 80px from 861px.
- Homepage CTA sign-off `margin-top: 40px` below 700px.
- Scroll margins 96px and 112px, which clear the sticky header.

Section padding is `--space-6` (64px) top and bottom. The hero is `--space-6` top and `--space-5` bottom.

## Layout

- Content column: `--max: 1120px`, centered, with `--edge` gutters. One shared left edge.
- Header: sticky, cream, 1px bottom rule. Inner row min height 72px, padding 16px top and bottom. Logo image height 60px, 56px at ≤860px, max width `min(280px, 72vw)`.
- Nav: text links, 16px, weight 600, min height 44px, horizontal padding 16px. Hover and current page show a blue underline. No pills.
- Below 660px the nav moves to its own row, aligned to the same `--edge` gutter as the logo. Labels are left aligned with a fixed gap, 13px, weight 600, uppercase, letter spacing 0.06em, ink color. The current page stays blue with the underline. Header padding above the logo, between logo and nav, and below the nav is 8px.
- Footer: the homepage closes with the blue CTA band (`.cta-band.cta-fold`) rather than a separate footer bar. Where `.site-footer` is used, it is 16px muted text with a top rule, and the bar stacks below 599px.
- Corners: square. Every `border-radius` on the site is 0. Do not add rounded corners.

## Breakpoints in the CSS

| Query | What changes |
| --- | --- |
| `min-width: 700px` | Two-column tracks, steps, services, consistency grid |
| `(min-width: 700px) and (max-width: 860px)` | Mid-tablet range adjustments between stacked mobile and desktop |
| `min-width: 861px` | Contact photo layout, 464px column, 80px gap |
| `min-width: 900px` | CTA art placed at the right, min height 276px |
| `min-width: 1100px` | Three columns for the secondary track grid |
| `max-width: 1099px` | Gallery mosaic 3 columns |
| `max-width: 899px` | Recovery columns stack; CTA art stacks, max 320px |
| `max-width: 860px` | Hero type shrinks; magazine, about, process and project grids become one column; reviews stack |
| `max-width: 700px` | Page edge becomes 16px |
| `max-width: 699px` | Portrait stacks; several grids become one column; service text drops to 16px; takeover-steps adjust |
| `max-width: 660px` | Nav takes its own row |
| `max-width: 599px` | Project pairs stack; footer bar stacks |
| `max-width: 540px` | Optional line break in project hero titles |
| `max-width: 419px` | Gallery mosaic 1 column |
| `max-width: 400px` | Hero h1 28px, CTA h2 24px |
| `max-width: 389px` | Phone nav gap tightens to 8px so five labels fit at 360px and 375px |
| `max-width: 360px` | Buttons stack |
| Contact container | `@container (min-width: 448px)` puts contact details in two columns |
| Reduced motion | `@media (prefers-reduced-motion: reduce)` disables or reduces transitions and animations |

Gallery mosaic: 4 columns by default, 3 at ≤1099px, 2 at ≤699px, 1 at ≤419px. Mosaic max width 1680px, wider than the 1120px content column, with 4px gutters.

## Components

- Buttons: `.btn` min height 48px, padding 0 24px, 16px, weight 600, blue fill, white text, square corners. Hover `#172554`. `.btn-ghost` is transparent with blue text and border, white fill on hover. On the blue CTA band the button is white with blue text.
- Text links: blue, underline offset 3px, hover `#172554`. Inline action links are weight 600 and at least 44px tall.
- Focus: `outline: 2px solid #1E3A8A`, offset 3px. On the blue band and on dark controls the outline is white. Gallery tiles use an inset white and blue ring.
- Cards: review cards have a 1px `--rule` border, 24px padding, no shadow, square corners. Work cards and services are separated by a 2px blue top rule, not boxes.
- Magazine cards: image with a bottom gradient caption, white 16px semibold underlined caption. Hover draws a 2px blue outline inside the image.
- Photo sets: `repeat(auto-fit, minmax(min(100%, 320px), 1fr))`, 16px gap. Photos are 3:2 in pairs and grids.
- Carousel controls and lightbox buttons: 44x44px, `#111` background, white icon.
- Lightbox image: max 92vw by 88vh.

## Before changing the UI

1. Read this file and `src/styles.css`.
2. List the tokens the change uses. Anything else goes to Designer & Web and Yves first.
3. Say which page types the change applies to, and which it must not.

## After changing the UI

Capture the rendered pages, then check them before presenting:

1. Widths: 1440 or 1280 desktop, 1100, 900, 860, 700, 660, 390 phone, and 360 for the tight nav.
2. Each affected page type: home, services, gallery, project or gallery detail, project-recovery (`.who-cols`, `.takeover-steps`, `.recovery-faq`), investment-builds, contact, and any other page touched. During iteration, re-capture only the changed views; run a full multi-page pass at final sign-off.
3. Interactive states: nav hover and current page, keyboard focus, button hover, carousel arrows, lightbox open, gallery tile hover and focus, sticky header while scrolling.
4. Check the shared left edge, spacing against the token scale, heading balance, one primary action, 44px targets, contrast, and that nothing is clipped or overlapping.
5. Fix issues that stay within these tokens and capture again. If a fix needs a new value or changes an approved design, show it instead.

Show before and after screenshots. Do not commit, merge or publish without Yves's approval.
