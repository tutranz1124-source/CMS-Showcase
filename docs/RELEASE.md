# Portfolio release candidate — final engineering baseline

Verified source revision: [35e7681](https://github.com/tutranz1124-source/CMS-Showcase/commit/35e7681eb8fef2fffee975c1521044a2d2a0863a), December 1, 2026. Feature scope is frozen. This is the tested portfolio candidate, not an internet-facing production release. Documentation-only follow-ups may have a newer source revision; this evidence is deliberately pinned to the tested commit.

## Verified acceptance gates

| Gate | Result |
| --- | --- |
| Python integration and packaging | 62 tests passed |
| JavaScript model regression | 16 tests passed |
| Chromium browser smoke | 4 tests passed |
| Packaged Chromium audit | 2 scenarios; 54 view/viewport combinations |
| Resource budgets | Shell 256 KiB, CSS 96 KiB, JS 96 KiB, photography 1,500 KiB limits passed |
| Windows and Ubuntu | Both clean packaged operational rehearsals passed |
| Release archive generation | Passed |
| Pages deployment | Passed |
| Deployed asset parity | All 30 allowlisted assets matched; root index also verified |
| Live Chromium | 16 view/viewport checks passed |
| Live Firefox | 16 view/viewport checks passed |
| Live WebKit | 16 view/viewport checks passed |

[Full successful CI](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525) · [Pages deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621465347) · [Live-review job log](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/job/142552706310)

The Windows and Ubuntu rehearsals cover dependency installation and reuse, actual startup, authentication and conditional writes, restart persistence, old session/token rejection, verified backup and separate recovery, and occupied-port rejection before database creation. The live job checks eight views at 375px and 1440px in three browser engines, responsive hero decoding, external/write requests, failed resources, JavaScript errors and targeted DOM accessibility/overflow conditions. All six browser/width runs passed.

## Release artifacts

| Artifact | Availability |
| --- | --- |
| [Local and static ZIPs + SHA-256 checksums](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15473296324) | Expires December 31, 2026 |
| [Packaged browser screenshot collection](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15472757974) | Expires December 15, 2026 |
| [Packaged browser audit report](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15472942984) | Expires December 15, 2026 |
| [Actual deployed browser audit and screenshots](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15471614875) | Expires December 15, 2026 |

GitHub sign-in may be required. Artifacts are expiring CI downloads, not permanent GitHub Releases. The fixed source SHA is the durable reference. To rebuild the tested distribution from a clean checkout:

```sh
git checkout 35e7681eb8fef2fffee975c1521044a2d2a0863a
python scripts/build_release.py release-dist --revision 35e7681eb8fef2fffee975c1521044a2d2a0863a
```

Archives are deterministic for identical inputs and revision. Runtime package versions are constrained, not wheel-hash pinned. Initial installation needs Python and access to the package index. See [installation guide](INSTALL.md).

## Remaining manual acceptance

| Check | Status |
| --- | --- |
| Human visual inspection of screenshots/live site | Not performed |
| Windows CMD double-click and graceful Ctrl+C | Not performed; CI uses process-tree termination |
| macOS installation and actual Safari | Not performed; automated WebKit passed |
| Real phone/tablet testing | Not performed |
| Recorded demo video | Not created |
| Full WCAG, Lighthouse or production certification | Not claimed |

These are explicit limitations rather than failed automated tests. Inspect the live capture artifact and perform the walkthrough in a fresh browser before recording a portfolio video. Use fictional data only. No additional major features are required for the portfolio scope.

## Release policy

The online demo uses the existing branch-based Pages deployment. The separate allowlisted publish workflow remains optional; deployment configuration was not changed. Local FastAPI is loopback-only, single-admin, single-worker. Never publish a database, credentials or private media. No formal Git tag or permanent GitHub Release has been created for this candidate.

## CV-ready wording

**FORM & FIELD — Full-stack CMS Showcase | Independent AI-assisted portfolio project**

- Built a fictional property CMS using JavaScript, FastAPI and SQLite, connecting draft/publish workflows, configurable website content, media management and synthetic campaign enquiries.
- Implemented validated JSON import/export, conditional content writes, bounded revision history and recovery, and verified SQLite backups.
- Established automated API, model and browser regressions, deterministic packaging, Windows/Ubuntu operational checks and live Chromium/Firefox/WebKit verification.

Select the two most relevant bullets for a concise CV. These describe a portfolio project, not paid client work, unaided authorship or commercial outcomes. Only claim personal skills you can explain and demonstrate.

[Live demo](https://tutranz1124-source.github.io/CMS-Showcase/) · [Case study](CASE_STUDY.md) · [Architecture](ARCHITECTURE.md)
