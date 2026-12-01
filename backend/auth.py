"""Single-admin local authentication: opaque, process-local sessions."""
from dataclasses import dataclass
import hashlib
import hmac
import json
import secrets
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

COOKIE = "cms_session"
SESSION_TTL = 8 * 60 * 60
MAX_SESSIONS = 64
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True)
class Session:
    csrf: str
    expires: float


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def same_origin(request: Request):
    expected = f"{request.url.scheme}://{request.url.netloc}"
    if request.headers.get("origin") != expected:
        raise HTTPException(403, "Same-origin request required")


class SessionStore:
    def __init__(self):
        self._sessions: dict[str, Session] = {}
        self._lock = Lock()

    def _prune(self, now):
        for key in [k for k, v in self._sessions.items() if v.expires <= now]:
            del self._sessions[key]

    def create(self, previous: str = ""):
        raw = secrets.token_urlsafe(32)
        session = Session(secrets.token_urlsafe(32), monotonic() + SESSION_TTL)
        with self._lock:
            self._prune(monotonic())
            if previous and len(previous) <= 128:
                self._sessions.pop(digest(previous), None)
            if len(self._sessions) >= MAX_SESSIONS:
                raise HTTPException(429, "Too many active sessions")
            self._sessions[digest(raw)] = session
        return raw, session

    def get(self, raw: str):
        if not raw or len(raw) > 128:
            return None
        with self._lock:
            self._prune(monotonic())
            return self._sessions.get(digest(raw))

    def revoke(self, raw: str):
        if raw and len(raw) <= 128:
            with self._lock:
                self._sessions.pop(digest(raw), None)


def build_auth(admin_token: str):
    router = APIRouter(prefix="/api/auth", tags=["auth"])
    sessions = SessionStore()
    bearer = HTTPBearer(auto_error=False)
    secret = admin_token.encode("ascii")

    def valid_token(value: str):
        # The configured secret is printable ASCII. Reject malformed or oversized
        # candidates before encoding; never echo their contents.
        return 32 <= len(value) <= 512 and value.isascii() and hmac.compare_digest(value.encode("ascii"), secret)

    def unauthorized():
        return HTTPException(401, "Admin authentication required", headers={"WWW-Authenticate": "Bearer"})

    def require_session(request: Request):
        session = sessions.get(request.cookies.get(COOKIE, ""))
        if session is None:
            raise unauthorized()
        if request.method not in SAFE_METHODS:
            same_origin(request)
            supplied = request.headers.get("x-csrf-token", "")
            if not hmac.compare_digest(supplied.encode("utf-8"), session.csrf.encode("ascii")):
                raise HTTPException(403, "Invalid CSRF token")
        return session

    def require_admin(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        # Explicit Authorization never falls back to a cookie.
        if "authorization" in request.headers:
            if credentials is None or not valid_token(credentials.credentials):
                raise unauthorized()
            return
        require_session(request)

    @router.post("/login")
    async def login(request: Request, response: Response):
        same_origin(request)
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
            raise HTTPException(415, "JSON required")
        # Do not echo invalid credentials in Pydantic validation errors.
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 4096:
                raise HTTPException(413, "Login request too large")
            body.extend(chunk)
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(400, "Invalid login request") from None
        if not isinstance(payload, dict) or set(payload) != {"token"} or not isinstance(payload["token"], str):
            raise HTTPException(400, "Invalid login request")
        value = payload["token"]
        if not value.isascii() or not valid_token(value):
            raise unauthorized()
        raw, session = sessions.create(request.cookies.get(COOKIE, ""))
        response.set_cookie(COOKIE, raw, max_age=SESSION_TTL, httponly=True,
                            secure=request.url.scheme == "https", samesite="strict", path="/api")
        return {"authenticated": True, "csrfToken": session.csrf, "expiresIn": SESSION_TTL}

    @router.get("/session")
    def session_status(request: Request):
        session = require_session(request)
        return {"authenticated": True, "csrfToken": session.csrf,
                "expiresIn": max(0, int(session.expires - monotonic()))}

    @router.post("/logout", status_code=204)
    def logout(request: Request):
        require_session(request)
        sessions.revoke(request.cookies.get(COOKIE, ""))
        response = Response(status_code=204)
        response.delete_cookie(COOKIE, path="/api", httponly=True,
                               secure=request.url.scheme == "https", samesite="strict")
        return response

    return router, require_admin
