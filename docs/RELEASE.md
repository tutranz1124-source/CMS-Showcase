# Portfolio release evidence

Verified application baseline: [726eb67](https://github.com/tutranz1124-source/CMS-Showcase/commit/726eb6750f4cd338c1b848cf9985765f0eec9fb7), December 1, 2026. This baseline precedes the documentation consolidation; verify subsequent revisions in Actions.

| Gate | Verified result |
| --- | --- |
| Python integration and packaging | 62 tests passed |
| JavaScript model tests | 16 passed |
| Browser smoke | 4 passed |
| Targeted Chromium audit | 2 scenarios, 54 combinations passed |
| Resource budgets | CI passed: shell 256 KiB, CSS 96 KiB, JS 96 KiB, photography 1,500 KiB limits |
| Windows and Ubuntu | Both clean extracted local application rehearsals passed |
| Release archive generation | Package job passed |
| Public Pages | Deployment passed |

[Verification workflow](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796) · [Pages deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620267185)

The Windows and Ubuntu rehearsal logs confirm all five stages: clean dependency installation and repeat preparation; startup/authentication/conditional write and enquiry; restart persistence with old token/session rejection; verified backup and separate recovery; occupied-port failure before database creation.

## Downloadable evidence

| Artifact | Availability |
| --- | --- |
| [Local and static ZIPs + checksums](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796/artifacts/15472776700) | Expires December 31, 2026 |
| [Desktop/mobile screenshots](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796/artifacts/15473165206) | Expires December 15, 2026 |
| [Browser audit report](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796/artifacts/15471603938) | Expires December 15, 2026 |

GitHub access may be required. These are CI artifacts, not permanent GitHub Releases. The screenshot artifact contains selected automated captures, not a reviewed video. The package manifest verifies files against their hashes; dependencies use exact version constraints, not wheel hashes.

## Remaining gates

| Gate | Status |
| --- | --- |
| Live deployment visual inspection | Pending |
| Manual Windows wrapper and graceful Ctrl+C | Pending; CI terminates disposable Windows process tree |
| macOS and Firefox/Safari | Pending |
| Real-device review | Pending |
| Recorded demo video | Not created |
| Full WCAG/Lighthouse or production certification | Not claimed |

The public deployment is the existing branch-based Pages site, distinct from the optional manual allowlisted publish workflow. Do not upload a database, credentials or private media. The local server is not deployed to Pages.

## CV-ready wording

**FORM & FIELD — Full-stack CMS Showcase | Independent AI-assisted portfolio project**

- Built a fictional property CMS using JavaScript, FastAPI and SQLite, connecting draft/publish workflows, configurable website content, media management and synthetic campaign enquiries.
- Implemented validated JSON import/export, conditional content writes, bounded revision history and recovery, and verified SQLite backups.
- Established automated API, model and Chromium regression tests, reproducible release packaging and clean-package operational checks on Windows and Ubuntu.

For a compact CV, select the two most relevant bullets. These describe an independent AI-assisted project, not paid work or unaided authorship. Only claim personal skills you can explain and demonstrate; do not use test counts as customer or production metrics.

[Live demo](https://tutranz1124-source.github.io/CMS-Showcase/) · [Case study](CASE_STUDY.md) · [Architecture](ARCHITECTURE.md)

## Live deployment verification

Documentation baseline [1761af0](https://github.com/tutranz1124-source/CMS-Showcase/commit/1761af092042c8e0e0575f2f14b767cb3e4e282d) passed [CI](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620805726) and [Pages deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620802881). A separate live-review CI job checks the actual HTTPS Pages response bytes against the allowlisted static package (including all ten photographs), then visits eight public/CMS views at 375px and 1440px in Chromium, Firefox and WebKit. It rejects external/write requests, failed resources, JavaScript errors, overflow and selected accessibility defects; Chromium captures five views at each width. It waits for matching application bytes within a bounded window to account for branch deployment lag. The report is a new pending gate, not yet verified. The package job remains independent of network-dependent checks. Automated WebKit is not actual Safari or real-device visual testing. A live-review artifact is not a human visual inspection.
