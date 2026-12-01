# UX/UI V8

Baseline a15afb3: Pages succeeded; backend/Node/static browser tests passed, local browser smoke timed out on hidden lead controls after clicking the public enquiry-to-CMS link. The precise causal chain was not established. V8 removes entrance motion from interactive ancestors, handles known admin transitions from the public view directly, and explicitly checks Leads visibility. No changes to authentication, APIs or persistence.

Presentation refinements span navigation targets, public forms, project and campaign links, project list search/status filters (browser view only), editor selected state, focus after saves, collapsed demo reset, settings layout, and mobile lead forms. Filters leave records intact. Existing fields and IDs retained. No dependency or media changes. New CI must validate the fixes; visual review remains outstanding.
