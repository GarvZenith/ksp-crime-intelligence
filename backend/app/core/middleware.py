"""Cross-cutting middleware: request IDs, audit trail, rate limiting, errors.

Deployment note: on Catalyst, API Gateway (service #18) provides routing and
throttling at the edge. This in-app limiter is the defence-in-depth layer that
also protects the service when it is reached directly (local runs, internal
calls), so both layers are complementary rather than redundant.
"""
from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.security import TokenError, decode_token
from app.services.audit import record_audit, should_audit


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attaches a request id and timing to every response (traceability)."""

    async def dispatch(self, request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        request.state.duration_ms = elapsed_ms
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-ms"] = str(elapsed_ms)
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window-per-client limiter (sliding window over a deque).

    Keyed by client IP. Bulk analytics endpoints are expensive, so the limit is
    intentionally conservative; adjust via KSP_RATE_LIMIT / KSP_RATE_WINDOW.
    """

    def __init__(self, app, limit: int = 120, window_seconds: int = 60):
        super().__init__(app)
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # Login ko general limiter se bahar rakho — warna zyada data browsing ke
        # baad user login hi nahi kar payega. (Login ki apni brute-force guard
        # separate honi chahiye; ye general throttle usse alag hai.)
        if (path.startswith(("/health", "/docs", "/openapi.json"))
                or path.endswith("/auth/login")):
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        now = time.time()
        hits = self._hits[client]
        while hits and now - hits[0] > self.window:
            hits.popleft()

        if len(hits) >= self.limit:
            retry_after = int(self.window - (now - hits[0])) + 1
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"error": "rate_limit_exceeded",
                         "message": "Too many requests. Please slow down.",
                         "retry_after_seconds": retry_after},
                headers={"Retry-After": str(retry_after)})

        hits.append(now)
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, self.limit - len(hits)))
        return response


class AuditMiddleware(BaseHTTPMiddleware):
    """Records every data-access request against the calling officer."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if not should_audit(path) or path.endswith("/auth/login"):
            return response  # login is audited explicitly (incl. failures)

        username, user_id = "anonymous", None
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            try:
                claims = decode_token(auth.split(" ", 1)[1].strip())
                username = claims.get("sub", "unknown")
                user_id = claims.get("uid")
            except TokenError:
                username = "invalid-token"

        record_audit(
            username=username, user_id=user_id, action=request.method, resource=path,
            query=str(request.url.query) or None, status_code=response.status_code,
            ip=request.client.host if request.client else None,
            duration_ms=getattr(request.state, "duration_ms", 0))
        return response


# --------------------------------------------------------------------------- #
# error handling
# --------------------------------------------------------------------------- #
def install_exception_handlers(app) -> None:
    """Uniform error envelope; never leaks stack traces to the client."""
    from fastapi.exceptions import RequestValidationError
    from starlette.exceptions import HTTPException as StarletteHTTPException

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "http_error", "message": exc.detail,
                     "request_id": getattr(request.state, "request_id", None)},
            headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error": "validation_error",
                     "message": "Request parameters are invalid",
                     "details": exc.errors()[:5],
                     "request_id": getattr(request.state, "request_id", None)})

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        # Full detail to server logs (Catalyst captures stdout), generic to client
        print(f"[error] {getattr(request.state, 'request_id', '-')} "
              f"{request.method} {request.url.path}: {type(exc).__name__}: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "internal_error",
                     "message": "An unexpected error occurred. It has been logged.",
                     "request_id": getattr(request.state, "request_id", None)})
