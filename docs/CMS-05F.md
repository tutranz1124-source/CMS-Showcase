# CMS-05F — portfolio release preparation

Baseline: 00cb261. The CI status lookup returned no combined statuses and no pull-request workflow runs. The available workflow lookup filters to pull-request-triggered runs; it cannot establish whether the main push workflow has finished or passed. A fresh direct git ls-remote attempt failed with DNS resolution for github.com. Runtime verification remains blocked in the assistant environment.

## Changes

- Replace the chronological README with an accurate current-state portfolio introduction, two-edition comparison, run/test commands and explicit limitations. Removed roadmap-only article/media-library claims.
- Add a standard-library packaging script for nine explicitly allowed static files and .nojekyll. Require a new output directory. Do not upload the repository root or backend, database, environment files, tests or internal reports.
- Exercise the exact package at /CMS-Showcase/ in the static Chromium test, including checks that excluded files return 404.
- Extend the existing workflow with an opt-in deployment job. It runs only for manual main dispatch with deploy_pages=true, depends on successful regression, and uses Pages-specific permissions and github-pages environment. No auto-deploy on push, no production secrets or paid services.

## Release gates

1. Verify all CI steps on the candidate revision. Fix failures before release.
2. Run local Windows verification and manually inspect desktop/mobile layout.
3. In GitHub repository Settings → Pages, select GitHub Actions as the publishing source; restrict github-pages deployment to main.
4. Manually dispatch CMS verification on main with the publish option enabled. Confirm successful Pages deployment and inspect the actual deployment URL. Do not claim a live demo before verification.

Static demo: prepared, not released. Local full-stack: private local testing only, pending runtime verification. Public backend: NO-GO. No feature additions, new runtime dependencies or database changes. This report is a preparation record, not a completed test report.
