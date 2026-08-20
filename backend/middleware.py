import time
import logging
from collections import defaultdict
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from backend.config import logger

# Sliding window rate limiter configurations
RATE_LIMIT_WINDOW_SEC = 60
RATE_LIMIT_MAX_REQ = 100
ip_request_timestamps = defaultdict(list)

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        client_ip = request.client.host if request.client else "unknown"
        
        # Clean outdated timestamps and verify rate limits
        now = time.time()
        ip_timestamps = ip_request_timestamps[client_ip]
        ip_request_timestamps[client_ip] = [t for t in ip_timestamps if now - t < RATE_LIMIT_WINDOW_SEC]
        
        if len(ip_request_timestamps[client_ip]) >= RATE_LIMIT_MAX_REQ:
            logger.warning(f"Rate limit exceeded for client IP: {client_ip} on path {request.url.path}")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Rate limit exceeded.",
                    "ip": client_ip,
                    "max_requests_per_minute": RATE_LIMIT_MAX_REQ
                }
            )
            
        # Log request timestamp
        ip_request_timestamps[client_ip].append(now)
        
        logger.info(f"Incoming request: {request.method} {request.url.path} from IP {client_ip}")
        
        try:
            response = await call_next(request)
            process_time = (time.time() - start_time) * 1000
            response.headers["X-Process-Time-Ms"] = f"{process_time:.2f}"
            logger.info(f"Completed request: {request.method} {request.url.path} - Status: {response.status_code} in {process_time:.2f}ms")
            return response
        except Exception as exc:
            process_time = (time.time() - start_time) * 1000
            logger.error(f"Failed request: {request.method} {request.url.path} - Error: {str(exc)} in {process_time:.2f}ms", exc_info=True)
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "An internal server error occurred.",
                    "message": str(exc) if request.app.debug else "Internal server error"
                }
            )
