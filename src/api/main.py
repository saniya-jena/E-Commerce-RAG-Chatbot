from contextlib import asynccontextmanager
import logging
import secrets
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from .endpoints import assistant, orders, products
from ..config import Settings
from .service import get_service

@asynccontextmanager
async def lifespan(_: FastAPI):
    """Load the cached embedding model once before accepting requests."""
    get_service()
    yield

# Initialize FastAPI app
settings = Settings()
app = FastAPI(
    title="Semantic Commerce API",
    description="Semantic product retrieval and protected order intelligence.",
    version="1.0.0",
    lifespan=lifespan,
)
session_secret = settings.SESSION_SECRET or secrets.token_urlsafe(32)
if not settings.SESSION_SECRET:
    logging.getLogger(__name__).warning("SESSION_SECRET is unset; generated development-only session secret.")
app.add_middleware(SessionMiddleware, secret_key=session_secret, https_only=not settings.DEBUG,
                   same_site="none" if not settings.DEBUG else "lax")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[item.strip() for item in settings.CORS_ORIGINS.split(",") if item.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(orders.router, prefix="/orders", tags=["orders"])
app.include_router(products.router, prefix="/products", tags=["products"])
app.include_router(assistant.router, prefix="/assistant", tags=["assistant"])

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/health/live")
async def health_live():
    return {"status": "live"}

@app.get("/health/ready")
async def health_ready():
    if not settings.PRODUCT_DATA_PATH.is_file() or not settings.ORDER_DATA_PATH.is_file():
        raise HTTPException(status_code=503, detail="Required datasets are unavailable.")
    try:
        get_service()
    except Exception as error:
        raise HTTPException(status_code=503, detail="Semantic search is not initialized.") from error
    return {"status": "ready"}

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Semantic Commerce API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health_check": "/health"
    }

if __name__ == "__main__":
    import uvicorn
    settings = Settings()
    uvicorn.run(
        "src.api.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
