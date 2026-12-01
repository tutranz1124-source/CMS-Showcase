# Editorial art-direction revision

Baseline: d7842f3. The public site has been revised toward an architecture-studio editorial composition rather than equal-size CRUD cards. The overlapping hero uses editable existing content, an asymmetrical 7/5 gallery with project sequence labels replaces identical card boxes, and a darker consultation chapter provides contrast. All visual embellishments are fixed presentation, not new CMS fields. Preserve the existing photo credits and stock-image fallback, fictional disclosure, public visibility, lead flow, route IDs and admin UI. No new dependencies or media sources.

Validation: static markup and binding checks during patch generation. Added public mobile overflow and editorial structure assertions to the existing smoke test. Prior revision CI and Pages succeeded; the current revision requires its own CI and Pages verification. No screenshot-based visual verification yet.
