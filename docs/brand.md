# ridgehop brand assets

The logo is a mountain ridge with a radio link hopping over it, from one node to the other.
All files live in [`docs/site/assets/brand/`](site/assets/brand/), so the docs site can serve them too.

| File | Use |
|---|---|
| `logo.svg`, `logo-1200.png` | Mark + wordmark for dark backgrounds (transparent). |
| `logo-ink.svg`, `logo-ink-1200.png` | Mark + wordmark for light backgrounds (transparent). |
| `logo-dark.svg`, `logo-dark-1200.png` | Mark + wordmark on the brand background, with padding. |
| `mark.svg`, `mark-512.png` | Mark only, for dark backgrounds (transparent). |
| `mark-ink.svg` | Mark only, for light backgrounds (transparent). |
| `icon.svg`, `icon-512.png`, `icon-192.png`, `apple-touch-icon.png` | App icon: the mark on a dark rounded square. Profile pictures, MCP bundle icon. |
| `favicon.svg`, `favicon.ico`, `favicon-32.png` | Browser tab icon (slightly thicker strokes so it reads at 16-32 px). |
| `og-logo.png` | Small logo pasted onto the Open Graph cards by `scripts/build_social_cards.py`. |

`docs/assets/social-preview.png` (1280x640, for the GitHub repository social preview) is built by
`scripts/build_repo_social.py` from `docs/assets/social-overlay.png`.

## Colours

| Name | Hex | Where |
|---|---|---|
| Background | `#070706` | Dark backgrounds, app icon |
| Bone | `#EAE5D8` | Ridge, nodes, wordmark |
| Mint | `#50D598` | The link |
| Ink | `#0B0B0A` | Ridge, nodes and wordmark on light backgrounds |
| Deep mint | `#1E9E68` | The link on light backgrounds |

Keep the mark's proportions, don't recolour the ridge and the link the same colour, and leave clear space around the
logo of at least the height of one node.
