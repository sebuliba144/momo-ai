"""
main.py — Entry point. Starts FastAPI + registers WhatsApp webhook.
Run locally: python main.py
Deploy:      Push to Railway / Render (reads PORT from environment)
"""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from dotenv import load_dotenv

from app.database  import init_db
from app.whatsapp  import router as whatsapp_router

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 MoMo AI starting up...")
    await init_db()
    logger.info("✅ Database ready")
    logger.info("✅ WhatsApp webhook ready at /webhook/whatsapp")
    logger.info("🤖 MoMo AI is LIVE")
    yield
    logger.info("🛑 MoMo AI shutting down...")

app = FastAPI(
    title="MoMo AI",
    description="AI-powered mobile money analyser for Africa 🌍",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(whatsapp_router)

@app.get("/")
async def root():
    return {"status": "running", "service": "MoMo AI", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy", "whatsapp": "active", "database": "connected"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
