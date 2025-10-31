"""
API Gateway
Central entry point for all microservices
"""
import sys
sys.path.insert(0, '/app')

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
import httpx
import uvicorn

from shared.config import Settings
from shared.logging import configure_logging, get_logger
from shared.middleware import setup_middleware
from shared.cache import init_cache

settings = Settings()
configure_logging(settings.log_level, settings.log_format)
logger = get_logger(__name__)

app = FastAPI(
    title="PI Law Platform - API Gateway",
    description="Central API gateway for all services",
    version="1.0.0"
)

setup_middleware(app, settings)

# Service URLs from environment
SERVICE_URLS = {
    "auth": "http://auth-service:8001",
    "cases": "http://case-service:8002",
    "ai": "http://ai-service:8003",
    "documents": "http://document-service:8004",
    "storage": "http://storage-service:8005",
    "m365": "http://m365-service:8006",
    "notifications": "http://notification-service:8007",
}

@app.on_event("startup")
async def startup():
    logger.info("Starting API Gateway...")
    cache = init_cache(settings.redis_url)
    await cache.connect()
    logger.info("API Gateway started")

@app.on_event("shutdown")
async def shutdown():
    from shared.cache import get_cache
    await get_cache().disconnect()

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "api-gateway"}

# Route to services
@app.api_route("/auth/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_auth(path: str, request: Request):
    return await proxy_request("auth", path, request)

@app.api_route("/cases/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_cases(path: str, request: Request):
    return await proxy_request("cases", path, request)

@app.api_route("/ai/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_ai(path: str, request: Request):
    return await proxy_request("ai", path, request)

@app.api_route("/documents/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_documents(path: str, request: Request):
    return await proxy_request("documents", path, request)

async def proxy_request(service: str, path: str, request: Request):
    """Proxy request to microservice"""
    try:
        url = f"{SERVICE_URLS[service]}/{path}"
        body = await request.body()

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=request.method,
                url=url,
                headers=dict(request.headers),
                content=body,
                timeout=30.0
            )

        return JSONResponse(
            content=response.json() if response.text else {},
            status_code=response.status_code
        )
    except Exception as e:
        logger.error(f"Proxy error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
