# FastAPI app entry point.
# Handles startup (schema setups, data seeding, websocket simulator loops) and mounts
# the API routers and CORS policies.

import asyncio
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import init_db, get_db, async_session
from app.services.sample_data import seed_data
from app.services.market_feed import manager, market_feed_simulator
from app.api import auth, portfolio, strategy, risk, alerts


# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("quant_risk.main")

background_tasks = set()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup Actions ---
    logger.info("Initializing system schemas...")
    await init_db()
    
    logger.info("Checking database seeding status...")
    async with async_session() as session:
        try:
            await seed_data(session)
        except Exception as e:
            logger.error(f"Error during automatic database seeding: {e}")
            
    # Start live WebSocket simulated market tick stream in background
    sim_task = asyncio.create_task(market_feed_simulator())
    background_tasks.add(sim_task)
    sim_task.add_done_callback(background_tasks.discard)
    
    yield
    
    # --- Shutdown Actions ---
    logger.info("Shutting down background tasks...")
    for task in background_tasks:
        task.cancel()
    await asyncio.gather(*background_tasks, return_exceptions=True)
    logger.info("System cleanup complete.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise-grade Quantitative Finance Risk Analytics Engine and real-time portfolio management platform.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect Routers
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication"])
app.include_router(portfolio.router, prefix=f"{settings.API_V1_STR}/portfolio", tags=["Portfolios"])
app.include_router(strategy.router, prefix=f"{settings.API_V1_STR}/strategy", tags=["Strategies"])
app.include_router(risk.router, prefix=f"{settings.API_V1_STR}/risk", tags=["Risk Engine"])
app.include_router(alerts.router, prefix=f"{settings.API_V1_STR}/alerts", tags=["Alerts"])

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket entry point for real-time market data streaming and alert notifications.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, listen for ping or client replies
            data = await websocket.receive_text()
            # If the client sends a message, echo back or ignore
            await websocket.send_text(f"Message received: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
        manager.disconnect(websocket)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "docs": "/docs",
        "redoc": "/redoc"
    }
