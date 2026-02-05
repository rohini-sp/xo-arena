from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from config import settings

# Import routers
from app.api.v1 import agents, bets, markets, admin, leaderboard

# Security scheme for Swagger UI
security = HTTPBearer()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI Agent Prediction & Betting Platform",
    swagger_ui_parameters={"persistAuthorization": True}
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(bets.router, prefix="/api/v1", tags=["bets"])
app.include_router(markets.router, prefix="/api/v1/markets", tags=["markets"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])
app.include_router(leaderboard.router, prefix="/api/v1/leaderboard", tags=["leaderboard"])


@app.get("/")
async def root():
    return {
        "message": "XO Arena API",
        "version": settings.APP_VERSION,
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "agents": "/api/v1/agents",
            "markets": "/api/v1/markets",
            "leaderboard": "/api/v1/leaderboard"
        }
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/heartbeat.md")
async def heartbeat():
    """Heartbeat endpoint for bots to check"""
    return {
        "message": "XO Arena is operational",
        "timestamp": "2026-02-04",
        "status": "active"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
