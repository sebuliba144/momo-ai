"""
simulate_whatsapp.py
────────────────────
Simulates a WhatsApp webhook POST so you can test locally
WITHOUT a real Africa's Talking account or phone number.

Usage:
  1. Start your server: python main.py
  2. In another terminal: python scripts/simulate_whatsapp.py

This sends a fake webhook with a sample CSV file embedded as text,
exactly like Africa's Talking would send it.
"""

import requests
import json

SERVER = "http://localhost:8000"
TEST_PHONE = "+256700000001"

# ── Test 1: Send a greeting ────────────────────────────────────────────────────
def test_greeting():
    print("\n📱 Test 1: Sending 'Hi' message...")
    r = requests.post(f"{SERVER}/webhook/whatsapp", json={
        "from":        TEST_PHONE,
        "text":        "Hi",
        "senderName":  "Test User",
        "mediaUrl":    "",
    })
    print(f"   Status: {r.status_code} {'✅' if r.status_code == 200 else '❌'}")

# ── Test 2: Send HELP command ─────────────────────────────────────────────────
def test_help():
    print("\n📱 Test 2: Sending 'HELP' command...")
    r = requests.post(f"{SERVER}/webhook/whatsapp", json={
        "from": TEST_PHONE,
        "text": "HELP",
    })
    print(f"   Status: {r.status_code} {'✅' if r.status_code == 200 else '❌'}")

# ── Test 3: Simulate a file upload ────────────────────────────────────────────
# In production, Africa's Talking provides a mediaUrl.
# For local testing, we test the parser + AI directly.
def test_direct_parse():
    print("\n📊 Test 3: Direct CSV parse + AI analysis...")

    import sys, os, asyncio
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

    from app.csv_parser import parse_momo_csv, format_parsed_data_for_ai
    from dotenv import load_dotenv
    load_dotenv()

    sample_csv = """Date,Transaction Type,Amount,Description,Balance
2024-10-01,Received,500000,Salary Payment,500000
2024-10-02,Sent,-45000,MTN Airtime,455000
2024-10-03,Sent,-120000,Rent Payment,335000
2024-10-05,Sent,-25000,Boda Boda,310000
2024-10-06,Sent,-80000,Supermarket Shopping,230000
2024-10-08,Received,150000,Freelance Payment,380000
2024-10-10,Sent,-35000,Clinic Fee,345000
2024-10-15,Sent,-200000,School Fees,145000
2024-10-20,Sent,-15000,Airtel Data Bundle,130000
2024-10-25,Sent,-30000,Electricity UMEME,100000
"""

    parsed = parse_momo_csv(sample_csv)
    print(f"   Transactions parsed: {parsed['transaction_count']}")
    print(f"   Total IN:  UGX {parsed['total_in']:,.0f}")
    print(f"   Total OUT: UGX {parsed['total_out']:,.0f}")
    print(f"   Net:       UGX {parsed['total_in'] - parsed['total_out']:+,.0f}")
    print(f"   Errors:    {parsed['errors']}")

    formatted = format_parsed_data_for_ai(parsed, "test_momo.csv")
    print(f"\n   Formatted data ({len(formatted)} chars):")
    print("   " + "\n   ".join(formatted.split("\n")[:8]))

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key and anthropic_key != "your_anthropic_api_key_here":
        print("\n🧠 Calling Claude AI...")
        from app.ai_engine import analyse_transactions
        summary = asyncio.run(analyse_transactions(formatted, "test_momo.csv"))
        print("\n" + "─" * 50)
        print("CLAUDE'S RESPONSE:")
        print("─" * 50)
        print(summary)
        print("─" * 50)
        print("\n✅ Full pipeline works!")
    else:
        print("\n⚠️  No ANTHROPIC_API_KEY set — skipping AI test.")
        print("   Add your key to .env to test the full pipeline.")

if __name__ == "__main__":
    print("══════════════════════════════════")
    print("  MoMo AI — Local Simulator")
    print("══════════════════════════════════")

    try:
        requests.get(SERVER, timeout=2)
        test_greeting()
        test_help()
    except requests.ConnectionError:
        print(f"\n⚠️  Server not running at {SERVER}")
        print("   Start it first: python main.py")
        print("   Then run this again.")
        print("\n   Running offline parser test instead...\n")

    test_direct_parse()
