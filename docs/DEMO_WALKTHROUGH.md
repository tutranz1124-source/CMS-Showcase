# Demonstration walkthrough

## Online (no setup)

Open the [website](https://tutranz1124-source.github.io/CMS-Showcase/) and [CMS workspace](https://tutranz1124-source.github.io/CMS-Showcase/#admin). Use a fresh private browser window for an isolated demonstration. Open Overview → Explore the CMS in five steps for an optional in-app guide. Fresh records include populated sample detail sections; older saved records are unchanged. All records are fictional and changes stay in that browser.

| Sequence | Action | Expected result |
| --- | --- | --- |
| 1. Public website | Browse the hero, properties and consultation section | Published projects only; accessible navigation |
| 2. Draft | In Projects, create a fictional property, enter title, location and description, choose a cover, keep Draft | Draft is listed in CMS but not public |
| 3. Publish | Reopen the property, optionally add highlights/gallery and choose Published; save | Property is visible in the public collection |
| 4. Website composition | Change the hero headline or section order in Settings | Compact preview updates; public copy remains unchanged before saving |
| 5. Campaign | In the project editor, select the bundled sample landing page and save; then open Campaigns | Published linked property appears in inventory |
| 6. Attribution | Select the linked property in the builder; use demo / cpc / portfolio-tour for the labels and generate the URL | First-party enquiry link with three UTM parameters |
| 7. Enquiry | Open the link and submit the sample enquiry | Saved synthetic record retains property and attribution |
| 8. Follow-up | Open Leads, select Contacted and save | Status changes; Overview and Campaigns reflect saved counts |

Do not enter real names, contact details, credentials or advertising account IDs. Reset controls operate on their named demo data only; closing a private window removes its browser-local state.

## Local technical demonstration

Follow the [installation guide](INSTALL.md) using a disposable database. Show admin authentication without recording the secret. Upload a small licensed or self-created image in Settings, assign it to a draft or hero, save and verify that deletion is blocked while in use. Publish a property, open its server-rendered URL, and confirm that the records survive restart. In Overview, export a JSON content package and preview an edited copy before confirming replacement. Inspect the new revision, preview a restore and confirm it. Stop the server and create a backup with the documented CLI; start the app on a separate copy to rehearse recovery.

## Suggested recording outline (about 2–3 minutes)

0:00–0:25 — Public website and mobile layout. 0:25–1:05 — Draft, media assignment, publishing. 1:05–1:30 — Live content preview. 1:30–2:00 — Tagged campaign and enquiry. 2:00–2:30 — Local architecture, security and CI evidence.

This is a recording script, not an existing video. The [verified CI workflow](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796) captures selected desktop/mobile views as a [downloadable artifact](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46620268796/artifacts/15473165206). Captures use synthetic data and block external requests. Static captures use the committed WebP photographs; local captures use bundled illustrations. They do not prove the live deployment is visually identical. For a portfolio video, record the actual live Pages view separately and keep credentials out of frame.

## Live presentation checks

The separate live-review job checks deployed asset parity and captures desktop/mobile Chromium screenshots from the actual Pages site, with Firefox and WebKit navigation checks. The [verified live-review artifact](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15471614875) contains the report and ten planned Chromium captures from the successful December 1 audit. All 48 browser/view/viewport checks passed; inspect the captures manually before recording. The test uses fresh browser contexts and read-only network requests, not shared backend records.
