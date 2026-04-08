"""
ai_engine.py — Loads SKILL.md and calls Claude API.
Your Skill becomes a live product here.
"""

import os
from pathlib import Path
import anthropic

SKILL_PATH = Path(__file__).parent.parent / "skill" / "SKILL.md"

def _load_skill():
    try:
        return SKILL_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise RuntimeError(f"SKILL.md not found at {SKILL_PATH}")

SYSTEM_PROMPT = _load_skill()

def _client():
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set in .env")
    return anthropic.Anthropic(api_key=key)

async def analyse_transactions(formatted_data: str, filename: str = "") -> str:
    """Send parsed transaction data to Claude. Returns plain-language summary."""
    try:
        response = _client().messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Please analyse my mobile money statement.\n\n{formatted_data}"
            }]
        )
        return response.content[0].text
    except anthropic.AuthenticationError:
        return "❌ AI authentication failed. Please contact support."
    except anthropic.RateLimitError:
        return "⏳ AI service is busy. Please try again in a moment."
    except Exception as e:
        return f"❌ AI error: {str(e)[:100]}. Please try again."

async def answer_followup(question: str, original_data: str, previous_summary: str) -> str:
    """Answer a follow-up question using the previous analysis as context."""
    try:
        response = _client().messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user",      "content": f"Here is my mobile money data:\n\n{original_data}"},
                {"role": "assistant", "content": previous_summary},
                {"role": "user",      "content": question},
            ]
        )
        return response.content[0].text
    except Exception as e:
        return f"❌ Could not answer: {str(e)[:80]}. Please try again."
