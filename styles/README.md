# CSS source ownership

Edit these sources, not the generated root `styles.css`. The numeric order is intentional and preserves the existing cascade. Some sections contain earlier shared overrides: do not move a rule just because its selector resembles another section.

| Source | Responsibility |
| --- | --- |
| `01-foundation.css` | Base controls, typography, original shared rules |
| `02-editorial-foundation.css` | Initial editorial layout, shared workspace, responsive foundations |
| `03-brand-and-imagery.css` | Brand, sidebar, image sources, legacy layout and motion |
| `04-editorial-refinements.css` | Editorial composition, atelier components and organic finish |
| `05-public-chapters.css` | Cinematic hero, habitat chapters, public gallery and consultation |
| `06-motion-and-workspace.css` | Motion, stable interaction, responsive workspace refinements |
| `07-media.css` | Catalog scenes, upload previews and media library |
| `08-content-editor.css` | Preview, dirty indicators and property storytelling |
| `09-business-workspace.css` | Overview, campaign inventory and link builder |
| `10-accessibility-and-demo.css` | Validation states, responsive targets, guide and responsive photo variants |

Generate and validate:

```sh
python scripts/build_styles.py
python scripts/build_styles.py --check
```

Commit both the edited source section(s) and the regenerated root stylesheet. Static packaging fails if the bundle is stale. The local server and Pages continue serving one root CSS file; source sections are not included in the allowlisted static package or local HTTP asset list. Keep image URLs relative to the root bundle (not the source directory).

For subsequent consolidation, move only independently verified rules, avoid introducing cascade layers or changing specificity without a visual baseline, and keep media queries in their existing relative positions. Shared root tokens are currently distributed across historical sections; inspect all declarations before changing a token. The first extraction deliberately preserves every byte and does not claim dead-rule elimination or a smaller CSS payload.
