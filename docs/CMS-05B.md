# CMS-05B — scoped security review

Reviewed the current local API, session guard, browser data paths, static allowlist and server-rendered pages at ab4cc7c.

## Fixed

- Default FastAPI Swagger/ReDoc pages loaded third-party scripts on the CMS origin. Replace them with a local, script-free /docs reference linking /openapi.json. API tooling remains available to local HTTP clients.
- Public lead intake previously lacked an explicit browser-origin and JSON media-type boundary. Reject mismatching Origin or cross-site/same-site Fetch Metadata on API mutations; require application/json on POST /api/leads. Origin-less non-browser API clients still work. Cookie-authenticated mutations continue to require the existing exact Origin and CSRF checks.
- Shared UI lacked CSP and frame/referrer protections. Use a same-origin-only script/style/connect policy with no inline script/style allowance; move the two inline styles into CSS. Keep the stricter script-free public project/campaign policy. Apply no-sniff, no-referrer, frame denial and same-origin resource policy to normal local responses, including handled errors. Static HTML gets a no-referrer meta tag.

## Existing controls reviewed (static inspection, not penetration testing)

Parameterized SQL values, server-side publication gates, admin dependencies, opaque hashed session identifiers, explicit bearer behavior, HttpOnly/SameSite cookies, escaped server HTML, textContent DOM rendering, HTTPS-only campaign URLs and an explicit file allowlist. External URLs are never fetched by the backend; they remain outbound links, not an SSRF-capable proxy. No intentional public API key or default admin credential.

## Residual risks / release boundaries

Single loopback process only; no public deployment approval. No rate limiting, general request-body limit, CAPTCHA, HTTPS termination, audit log, dependency vulnerability scan or full browser verification yet. Random admin token required. Other local processes are not isolated by port-specific cookies; do not run untrusted localhost services. Lead notes/UTM are fictional only and must not contain personal data. Origin checks are browser protections, not authentication for public synthetic intake. Browser-local demo remains editable by anyone using that browser. Dependency/runtime/security regression testing remains pending. Four new test methods authored but not run. No schema or dependency changes.
