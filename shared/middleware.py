"""
FastAPI middleware for security, logging, and monitoring
"""
import time
import uuid
from typing import Callable
from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from .logging import get_logger, audit_logger
from .cache import get_cache
from prometheus_client import Counter, Histogram

logger = get_logger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request/response logging"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Log request
        logger.info(
            "request_started",
            request_id=request_id,
            method=request.method,
            url=str(request.url),
            client_ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )

        start_time = time.time()

        try:
            response = await call_next(request)

            # Calculate duration
            duration = time.time() - start_time

            # Log response
            logger.info(
                "request_completed",
                request_id=request_id,
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                duration=duration,
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            duration = time.time() - start_time

            logger.error(
                "request_failed",
                request_id=request_id,
                method=request.method,
                url=str(request.url),
                duration=duration,
                error=str(e),
            )
            raise


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Middleware for Prometheus metrics"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip metrics endpoint
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        endpoint = request.url.path

        # Measure request duration
        start_time = time.time()

        try:
            response = await call_next(request)

            # Record metrics
            duration = time.time() - start_time
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=response.status_code).inc()
            REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)

            return response

        except Exception as e:
            # Record error metrics
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=500).inc()
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting using Redis"""

    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ready", "/metrics"]:
            return await call_next(request)

        # Get client identifier (IP or user ID)
        client_ip = request.client.host if request.client else "unknown"
        user_id = getattr(request.state, "user_id", None)
        client_id = user_id or client_ip

        # Rate limit key
        rate_limit_key = f"rate_limit:{client_id}:{int(time.time() / 60)}"

        try:
            cache = get_cache()

            # Get current request count
            current_count = await cache.get(rate_limit_key)

            if current_count is None:
                # First request in this minute
                await cache.set(rate_limit_key, 1, ttl=60)
            elif int(current_count) >= self.requests_per_minute:
                # Rate limit exceeded
                logger.warning(
                    "rate_limit_exceeded",
                    client_id=client_id,
                    requests=current_count,
                    limit=self.requests_per_minute,
                )

                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "detail": "Rate limit exceeded. Please try again later.",
                        "retry_after": 60
                    },
                    headers={"Retry-After": "60"}
                )
            else:
                # Increment counter
                await cache.increment(rate_limit_key)

        except Exception as e:
            # Don't fail requests if rate limiting fails
            logger.error(f"Rate limiting error: {e}")

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        return response


class HIPAAComplianceMiddleware(BaseHTTPMiddleware):
    """Middleware for HIPAA compliance logging"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get user information
        user_id = getattr(request.state, "user_id", None)
        client_ip = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")

        # Check if this is an access to protected health information
        is_phi_access = self._is_phi_endpoint(request.url.path)

        if is_phi_access and user_id:
            # Log PHI access
            audit_logger.log_access(
                user_id=user_id,
                resource_type=self._get_resource_type(request.url.path),
                resource_id=self._get_resource_id(request),
                action=request.method,
                ip_address=client_ip,
                user_agent=user_agent,
            )

        response = await call_next(request)

        return response

    @staticmethod
    def _is_phi_endpoint(path: str) -> bool:
        """Check if endpoint deals with PHI"""
        phi_patterns = [
            "/cases/",
            "/clients/",
            "/medical-records/",
            "/documents/",
        ]
        return any(pattern in path for pattern in phi_patterns)

    @staticmethod
    def _get_resource_type(path: str) -> str:
        """Extract resource type from path"""
        if "/cases/" in path:
            return "case"
        elif "/clients/" in path:
            return "client"
        elif "/medical-records/" in path:
            return "medical_record"
        elif "/documents/" in path:
            return "document"
        return "unknown"

    @staticmethod
    def _get_resource_id(request: Request) -> str:
        """Extract resource ID from request"""
        path_params = request.path_params
        return path_params.get("id") or path_params.get("case_id") or "unknown"


def setup_cors(app, origins: list[str]):
    """Setup CORS middleware"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )


def setup_middleware(app, settings):
    """Setup all middleware for the application"""
    # CORS (must be first)
    setup_cors(app, settings.cors_origins)

    # Security headers
    app.add_middleware(SecurityHeadersMiddleware)

    # HIPAA compliance
    app.add_middleware(HIPAAComplianceMiddleware)

    # Rate limiting
    if settings.rate_limit_enabled:
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=settings.rate_limit_per_minute
        )

    # Prometheus metrics
    if settings.prometheus_enabled:
        app.add_middleware(PrometheusMiddleware)

    # Logging (should be last)
    app.add_middleware(LoggingMiddleware)

    logger.info("Middleware setup completed")
