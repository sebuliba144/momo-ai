"""
whatsapp.py — WhatsApp handler using Twilio.
Receives webhook POST requests from Twilio, processes files and messages, sends replies.
"""

import os
import logging
import httpx
from fastapi import APIRouter, Request, Response

from .csv_parser import parse_momo_csv, format_parsed_data_for_ai
from .ai_engine  import analyse_transactions, answer_followup
from .database   import (get_or_create_user, can_analyse,
                         save_analysis, get_last_analysis)

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Message templates ─────────────────────────────────────────────────────────

WELCOME = """👋 *Welcome to MoMo AI!*

I read your mobile money statement and tell you exactly where your money went — in plain language, in seconds.

*What I support:*
✅ MTN MoMo (Uganda)
✅ Airtel Money
✅ M-Pesa (Kenya)
✅ Wave & Chipper Cash

*How to start:*
1. Download your statement from your MoMo app (CSV format)
2. Send the file here
3. Get your full analysis in ~20 seconds 📊

Send me your CSV file now! 📎

_Free tier: 2 analyses/month. Reply *UPGRADE* for more._"""

HELP = """*MoMo AI — Help* 🤖

*Commands:*
• *HELP* — This guide
• *UPGRADE* — View plans
• *LAST* — Your last analysis

*How to get your CSV:*
• *MTN MoMo:* App → Statement → Download CSV
• *Airtel Money:* Dial *185# → My Account → Statement
• *M-Pesa:* MySafaricom app → Transactions → Download

*Supported:* .csv files

Any questions? Just type them here."""

UPGRADE = """📈 *Upgrade Your Plan*

🆓 *Free* (Current)
• 2 analyses per month

⭐ *Personal — UGX 15,000/month*
• Unlimited analyses
• Month-to-month comparison
• Budget alerts
• PDF reports

🏢 *Business — UGX 80,000/month*
• Everything in Personal
• Up to 5 team members
• Bookkeeper-ready reports
• Tax summary

*To upgrade:*
Reply *UPGRADE* and we will send you the payment details and plan activation steps. ✅"""

PROCESSING = "⏳ Got your file! Analysing your transactions...\n\n_This takes about 15–20 seconds._"

FILE_ERROR = """❌ I could not read that file.

Please make sure:
• It is a *.csv* file (not a photo or PDF)
• It came from your mobile money app
• It is not password protected

Which provider is it from? I can help you export it correctly."""


# ── Send WhatsApp message via Twilio ────────────────────────────────

async def _send_message_twilio(to: str, body: str) -> bool:
    """Send a WhatsApp message using Twilio."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER", "")

    if not account_sid or not auth_token or not from_number:
        logger.error("Twilio credentials not set in .env")
        return False

    to_clean = to.replace("whatsapp:", "").strip()
    if not to_clean.startswith("+"):
        to_clean = "+" + to_clean
    if not from_number.startswith("whatsapp:"):
        from_number = f"whatsapp:{from_number}"
    to_whatsapp = f"whatsapp:{to_clean}"

    try:
        async with httpx.AsyncClient(auth=(account_sid, auth_token)) as client:
            response = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json",
                data={"From": from_number, "To": to_whatsapp, "Body": body},
                timeout=30.0,
            )
            if response.status_code not in (200, 201):
                logger.error(f"Twilio send failed [{response.status_code}]: {response.text[:200]}")
                return False
            logger.info(f"Twilio message sent to {to_whatsapp}")
            return True
    except Exception as e:
        logger.error(f"Twilio send error to {to_whatsapp}: {e}")
        return False


async def send_message(to: str, body: str):
    """Send a WhatsApp message using Twilio."""
    if await _send_message_twilio(to, body):
        return
    logger.error("Failed to send WhatsApp message via Twilio.")


async def _download_file_twilio(media_url: str) -> bytes | None:
    """Download a file from Twilio media URL."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    if not account_sid or not auth_token:
        logger.error("Twilio credentials not set for media download")
        return None

    try:
        async with httpx.AsyncClient(auth=(account_sid, auth_token)) as client:
            r = await client.get(
                media_url,
                timeout=60.0,
                follow_redirects=True,
            )
            if r.status_code == 200:
                return r.content
            logger.error(f"Twilio file download failed [{r.status_code}]: {media_url}")
            return None
    except Exception as e:
        logger.error(f"Twilio file download error: {e}")
        return None


async def download_file(media_url: str) -> bytes | None:
    """Download a file from Twilio."""
    return await _download_file_twilio(media_url)


# ── Main webhook handler ──────────────────────────────────────────────────────

@router.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Receives incoming WhatsApp webhook events from Twilio.
    Twilio sends a POST with form-encoded data for every message.
    """
    try:
        data = await request.json()
    except Exception:
        # Some providers send form data
        form = await request.form()
        data = dict(form)

    logger.info(f"Webhook received: {str(data)[:300]}")

    phone = (data.get("From") or data.get("from") or "").replace("whatsapp:", "").strip()
    text = (data.get("Body") or data.get("body") or data.get("text") or "").strip()
    num_media = int(data.get("NumMedia") or data.get("num_media") or 0)
    media_url = ""
    file_name = data.get("fileName") or data.get("filename") or "statement.csv"

    if num_media and data.get("MediaUrl0"):
        media_url = data.get("MediaUrl0")
        media_type = data.get("MediaContentType0", "").lower()
        if "csv" in media_type:
            file_name = "statement.csv"
        elif "spreadsheet" in media_type:
            file_name = "statement.xlsx"
        else:
            file_name = "statement.csv"
    else:
        media_url = data.get("mediaUrl") or data.get("media_url") or ""

    name = (data.get("ProfileName") or data.get("profileName") or
            data.get("senderName") or data.get("displayName") or "")

    if not phone:
        return Response(status_code=200)

    # Ensure user exists
    await get_or_create_user(phone=phone, name=name, platform="whatsapp")

    # ── Route the message ─────────────────────────────────────────────────────

    # File received → run analysis
    if media_url:
        await handle_file(phone, media_url, file_name)

    # Text commands
    elif text.upper() in ("HI", "HELLO", "START", "HEY"):
        await send_message(phone, WELCOME)

    elif text.upper() == "HELP":
        await send_message(phone, HELP)

    elif text.upper() == "UPGRADE":
        await send_message(phone, UPGRADE)

    elif text.upper() == "LAST":
        await handle_last(phone)

    elif text.upper() == "PAID":
        await send_message(phone,
            "✅ Payment noted! We will verify and activate your account within 1 hour.\n"
            "Thank you for upgrading! 🎉")

    # Follow-up question
    elif text:
        await handle_followup(phone, text)

    # Always return 200 — Twilio expects a 200 response for successful delivery
    return Response(status_code=200)


# ── Action handlers ───────────────────────────────────────────────────────────

async def handle_file(phone: str, media_url: str, filename: str):
    """Full analysis workflow when a file is received."""

    # Check file type
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    if ext not in ("csv", "xlsx", "xls"):
        await send_message(phone, FILE_ERROR)
        return

    # Check usage limits
    allowed, limit_msg = await can_analyse(phone)
    if not allowed:
        await send_message(phone, limit_msg)
        return

    # Acknowledge receipt
    await send_message(phone, PROCESSING)

    # Download the file
    file_bytes = await download_file(media_url)
    if not file_bytes:
        await send_message(phone, "❌ Could not download your file. Please try sending it again.")
        return

    # Parse the CSV
    try:
        content = file_bytes.decode("utf-8-sig", errors="replace")
        parsed  = parse_momo_csv(content)
    except Exception as e:
        logger.error(f"Parse error {phone}: {e}")
        await send_message(phone, FILE_ERROR)
        return

    if parsed["transaction_count"] == 0:
        await send_message(phone,
            "❌ No transactions found in that file.\n\n"
            "Please send a CSV statement from your mobile money provider.\n"
            "Type *HELP* to see how to export your statement.")
        return

    formatted = format_parsed_data_for_ai(parsed, filename)

    # Call Claude AI
    summary = await analyse_transactions(formatted, filename)

    # Append usage note for free tier users
    if limit_msg:
        summary += f"\n\n_{limit_msg}_"

    # Send reply
    await send_message(phone, summary)

    # Save to database
    await save_analysis(
        phone=phone, filename=filename,
        total_in=parsed["total_in"], total_out=parsed["total_out"],
        transaction_count=parsed["transaction_count"],
        currency=parsed.get("currency_hint", ""),
        formatted_data=formatted, ai_summary=summary,
    )
    logger.info(f"Analysis complete — {phone}, {parsed['transaction_count']} transactions")


async def handle_last(phone: str):
    """Send the user's most recent analysis."""
    analysis = await get_last_analysis(phone)
    if not analysis:
        await send_message(phone,
            "You have not run any analyses yet.\nSend me a CSV file to get started! 📎")
        return
    date_str = analysis.created_at.strftime("%d %b %Y")
    await send_message(phone, f"📊 *Your last analysis* ({date_str})\n\n{analysis.ai_summary}")


async def handle_followup(phone: str, question: str):
    """Answer a follow-up question using the last analysis as context."""
    last = await get_last_analysis(phone)
    if not last:
        await send_message(phone,
            "Send me your mobile money CSV file first and I will analyse it for you! 📎\n"
            "Type *HELP* if you need guidance.")
        return
    answer = await answer_followup(question, last.formatted_data, last.ai_summary)
    await send_message(phone, answer)
