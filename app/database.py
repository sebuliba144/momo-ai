"""
database.py — Users, usage tracking, analysis history.
SQLite locally → Supabase PostgreSQL in production (same code, change DATABASE_URL).
"""

import os
from datetime import datetime, date
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, select, func

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./momo_bot.db")
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    phone      = Column(String, unique=True, nullable=False, index=True)
    platform   = Column(String, default="whatsapp")
    name       = Column(String, default="")
    tier       = Column(String, default="free")      # free | personal | business
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen  = Column(DateTime, default=datetime.utcnow)

class Analysis(Base):
    __tablename__ = "analyses"
    id                = Column(Integer, primary_key=True, autoincrement=True)
    phone             = Column(String, nullable=False, index=True)
    filename          = Column(String, default="")
    total_in          = Column(Float, default=0.0)
    total_out         = Column(Float, default=0.0)
    transaction_count = Column(Integer, default=0)
    currency          = Column(String, default="")
    formatted_data    = Column(Text, default="")
    ai_summary        = Column(Text, default="")
    created_at        = Column(DateTime, default=datetime.utcnow)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_or_create_user(phone: str, name: str = "", platform: str = "whatsapp") -> User:
    async with AsyncSessionLocal() as s:
        r = await s.execute(select(User).where(User.phone == phone))
        user = r.scalar_one_or_none()
        if user:
            user.last_seen = datetime.utcnow()
            if name: user.name = name
            await s.commit(); return user
        user = User(phone=phone, name=name, platform=platform)
        s.add(user); await s.commit(); await s.refresh(user)
        return user

async def get_user_tier(phone: str) -> str:
    async with AsyncSessionLocal() as s:
        r = await s.execute(select(User.tier).where(User.phone == phone))
        return r.scalar_one_or_none() or "free"

async def get_monthly_usage(phone: str) -> int:
    async with AsyncSessionLocal() as s:
        today = date.today()
        r = await s.execute(
            select(func.count(Analysis.id))
            .where(Analysis.phone == phone)
            .where(Analysis.created_at >= datetime(today.year, today.month, 1))
        )
        return r.scalar() or 0

async def can_analyse(phone: str) -> tuple[bool, str]:
    limit = int(os.getenv("FREE_ANALYSES_PER_MONTH", "2"))
    tier  = await get_user_tier(phone)
    if tier in ("personal", "business"): return True, ""
    usage = await get_monthly_usage(phone)
    if usage < limit:
        return True, f"(Free tier: {limit - usage - 1} analysis remaining this month)"
    return False, (
        f"🔒 You have used your {limit} free analyses this month.\n\n"
        "Upgrade to Personal (UGX 15,000/month) for unlimited analyses.\n\n"
        "Reply *UPGRADE* to learn more. 📈"
    )

async def save_analysis(phone, filename, total_in, total_out,
                        transaction_count, currency, formatted_data, ai_summary):
    async with AsyncSessionLocal() as s:
        a = Analysis(phone=phone, filename=filename, total_in=total_in,
                     total_out=total_out, transaction_count=transaction_count,
                     currency=currency, formatted_data=formatted_data, ai_summary=ai_summary)
        s.add(a); await s.commit(); await s.refresh(a); return a

async def get_last_analysis(phone: str):
    async with AsyncSessionLocal() as s:
        r = await s.execute(
            select(Analysis).where(Analysis.phone == phone)
            .order_by(Analysis.created_at.desc()).limit(1)
        )
        return r.scalar_one_or_none()
