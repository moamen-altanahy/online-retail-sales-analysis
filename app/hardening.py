"""Request handling shared by this app: a request id, security headers, gzip, a JSON
answer for an unexpected error, and a small per-address limiter for writes."""

import time
import uuid
from collections import defaultdict, deque

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.gzip import GZipMiddleware

GZIP_MIN_BYTES = 500


class RequestContext(BaseHTTPMiddleware):
    """Gives every request an id, echoes the caller's id back, and times the answer."""

    async def dispatch(self, request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = rid
        started = time.monotonic()
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Response-Time-ms"] = str(int((time.monotonic() - started) * 1000))
        return response


class SecurityHeaders(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        return response


class WindowLimiter:
    """Counts actions per key inside a sliding window. Small, in-process, no dependency."""

    def __init__(self, limit, window_seconds):
        self.limit = limit
        self.window = window_seconds
        self.hits = defaultdict(deque)

    def allow(self, key):
        now = time.monotonic()
        bucket = self.hits[key]
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False, int(self.window - (now - bucket[0])) + 1
        bucket.append(now)
        if len(self.hits) > 5000:
            self.hits.clear()
        return True, 0


def client_ip(request):
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def install(app):
    """Wires the pieces above onto a FastAPI app."""
    app.add_middleware(GZipMiddleware, minimum_size=GZIP_MIN_BYTES)
    app.add_middleware(SecurityHeaders)
    app.add_middleware(RequestContext)

    @app.exception_handler(Exception)
    async def _unhandled(request, exc):  # noqa: ANN001
        rid = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "server_error",
                    "message": "An unexpected error happened. The request id is in the X-Request-ID header.",
                    "request_id": rid,
                }
            },
        )
