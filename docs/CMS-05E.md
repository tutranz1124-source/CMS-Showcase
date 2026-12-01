# CMS-05E — verification gate

Baseline: 3616f7a. Feature freeze remains in effect.

Direct checkout attempt in the assistant environment failed: DNS resolution for github.com. Local Python, Node, FastAPI, Pydantic, httpx, Uvicorn and Playwright are installed but the committed sources cannot be checked out there. Existing backend and model tests are not represented as passing.

Add a single GitHub Actions workflow with read-only permissions, no production credentials, Python syntax checks, Node syntax checks, existing backend and model suites, and two Chromium smoke tests. Tests use disposable SQLite files and fresh browser contexts. They cover demo persistence, property creation/publishing, local login/session restore, public clean URLs, consultation, lead update, logout and mobile horizontal overflow. The static HTTP server serves the checkout only during isolated tests; it is not a deployment method.

Release gate: all CI steps pass on the exact candidate revision, plus local Windows verification and manual desktop/mobile visual review. No actual Pages deployment, live ads, real customer data or public backend approval. Playwright is a test-only dependency. CI run status must be verified separately if not accessible during this session.
