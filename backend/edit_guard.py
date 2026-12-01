"""Content-based optimistic concurrency for local CMS editing."""
import hashlib
import hmac
import json
import re

from fastapi import HTTPException, Request


def edit_token(resource, record):
    data = json.dumps([resource, record], ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return '"' + hashlib.sha256(data).hexdigest() + '"'


def require_current(request: Request, resource, record):
    supplied = request.headers.get("if-match")
    # Preserve the documented bearer API contract. Cookie-authenticated UI
    # writes must carry a token; bearer callers may opt into the same guard.
    if supplied is None:
        if "authorization" in request.headers:
            return
        raise HTTPException(428, "Review current content before saving. Reload the workspace.")
    if not re.fullmatch(r'"[0-9a-f]{64}"', supplied):
        raise HTTPException(400, "Invalid content edit token")
    if not hmac.compare_digest(supplied, edit_token(resource, record)):
        raise HTTPException(412, "Saved content changed since it was loaded. Your edits have not been saved. Copy your changes before reloading.")
