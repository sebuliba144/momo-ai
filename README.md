# MoMo AI 🤖🌍

**AI-powered mobile money transaction analyser for Africa.**  
Reads MTN MoMo, Airtel Money, M-Pesa, Wave, and Chipper Cash statements.  
Delivers plain-language financial summaries via WhatsApp in 20 seconds.  
Built in Uganda 🇺🇬 for 94M+ African mobile money users.

---

## 🎯 Problem & Solution

### The Problem
- 94M+ African mobile money users have **no tools** to understand their transaction statements
- Western fintech (Mint, YNAB, PocketGuard) built for Visa cards—**not African mobile money**
- Accountants charge UGX 100,000–200,000/month to analyze what AI should do in 20 seconds

### The Solution
1. User sends their CSV statement to WhatsApp
2. MoMo AI reads and categorizes every transaction
3. Returns a plain-language summary with:
   - 💰 Spending breakdown by category
   - ⚠️ Anomaly flags (unusual transactions)
   - 💡 One actionable money tip

**Free to start. Works on any phone.**

---

## 🏗️ Project Structure

```
momo-ai/
├── main.py                          # FastAPI entry point
├── app/
│   ├── __init__.py
│   ├── whatsapp.py                  # WhatsApp webhook handler
│   ├── ai_engine.py                 # Claude API integration
│   ├── csv_parser.py                # CSV parsing (5 formats)
│   ├── database.py                  # SQLAlchemy ORM + async
│   └── billing.py                   # [TODO] Payment integration
├── skill/
│   └── SKILL.md                     # Claude's system prompt
├── scripts/
│   └── simulate_whatsapp.py         # Local testing
├── tests/
│   └── test_parser.py               # CSV parser tests
├── web/
│   └── index.html                   # Landing page [TODO]
├── .env.example                     # Environment template
├── .gitignore
├── requirements.txt
├── Dockerfile
├── LICENSE
└── README.md
```

---

## ⚡ Quick Start

### 1. Clone and install
```bash
git clone https://github.com/sebuliba144/momo-ai.git
cd momo-ai
pip install -r requirements.txt
```

### 2. Create .env file
```bash
cp .env.example .env
```

### 3. Fill in API credentials
```env
ANTHROPIC_API_KEY=sk-ant-...         # console.anthropic.com
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+1415XXXXXXX
```

### 4. Run tests (no API keys needed)
```bash
python tests/test_parser.py
```

### 5. Test locally
```bash
# Terminal 1: Start server
python main.py

# Terminal 2: Simulate WhatsApp message
python scripts/simulate_whatsapp.py
```

### 6. Deploy to Railway
```bash
git add .
git commit -m "Initial MoMo AI"
git push origin main

# Then connect GitHub repo on railway.app
# Add .env variables in Railway dashboard
```

---

## 🔧 Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **Messaging** | Twilio WhatsApp | Reliable WhatsApp delivery for African users |
| **Backend** | Python 3.11+ / FastAPI | One language end-to-end |
| **AI** | Anthropic Claude Haiku | $0.01 per analysis, fast |
| **CSV Parsing** | Pure Python (no AI) | Deterministic, auditable |
| **Database** | SQLite → Supabase PostgreSQL | Zero local setup, scales easily |
| **Hosting** | Railway.app | Free tier, auto-deploy, HTTPS |

---

## 📊 CSV Formats Supported

| Provider | Delimiter | Key Column |
|----------|-----------|-----------|
| **MTN MoMo Uganda** | Comma | Single "Amount" |
| **Airtel Money** | Semicolon | "Debit" / "Credit" split |
| **M-Pesa Kenya** | Comma | "Transaction Amount" |
| **Wave** | Comma | "Value" |
| **Chipper Cash** | Comma | "Paid Amount" |

Parser:
- ✅ Auto-detects delimiter
- ✅ Maps column names via aliases
- ✅ Cleans amounts (1,500,000 → 1500000)
- ✅ Detects currency (UGX, KES, GHS, NGN, TZS)
- ✅ Pure Python arithmetic

---

## 🤖 AI Engine

Claude receives parsed transaction data + `skill/SKILL.md` system prompt

Returns:
```
📊 YOUR [MONTH] SUMMARY
💰 Money In / 💸 Money Out / 📈 Net
─────────────────
💸 WHERE YOUR MONEY WENT
[emoji] Category: Amount (%) 
─────────────────
⚠️ WORTH A LOOK
[1–3 flagged transactions]
─────────────────
💡 ONE THING TO TRY NEXT MONTH
[Specific, culturally aware tip]
```

**Max tokens:** 1000 per analysis | **Cost:** ~$0.01

---

## 💰 Pricing Tiers

| Tier | Price | Features |
|------|-------|----------|
| **Free** | UGX 0 | 2 analyses/month |
| **Personal** | UGX 15,000/mo | Unlimited, comparisons, PDF |
| **Business** | UGX 80,000/mo | Teams, bookkeeper reports, tax |

**B2B Targets:** SACCOs, MFIs, NGOs

---

## 🧪 Testing

```bash
python tests/test_parser.py
```

**Test Coverage:**
- ✅ MTN MoMo (comma)
- ✅ Airtel (semicolon, split columns)
- ✅ Amounts with commas (1,500,000)
- ✅ Invalid files
- ✅ AI formatting

---

## 📱 WhatsApp Commands

| Command | Response |
|---------|----------|
| File | Parse CSV → Claude → Summary |
| `HI` / `HELLO` | Welcome message |
| `HELP` | Help guide |
| `UPGRADE` | Plan menu |
| `LAST` | Last analysis |
| `PAID` | Payment confirmation |
| Any text | Answer (uses last analysis) |

---

## 🚀 Development Phases

| Phase | Status | Features |
|-------|--------|----------|
| **1 — WhatsApp Bot** | ✅ COMPLETE | CSV parser, Claude AI, database |
| **2 — Billing** | 🔨 IN PROGRESS | Payments, plans, upgrades |
| **3 — Web Dashboard** | 📋 PLANNED | History, charts, PDF, alerts |
| **4 — Scale** | 📋 PLANNED | Kenya, Ghana, Nigeria, API |

---

## 🌍 Market Context

**Primary Users:**
- 🏪 Small business owners
- 🏍️ Boda boda operators
- 💼 Salaried workers

**Geographic Priority:**
1. 🇺🇬 Uganda (20M+ users)
2. 🇰🇪 Kenya (30M+ users)
3. 🇬🇭 Ghana (17M+ users)
4. 🇳🇬 Nigeria (5M+ users)
5. 🇸🇳 Senegal (8M+ users)

---

## 🤝 Environment Variables

```env
ANTHROPIC_API_KEY=sk-ant-...
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+1415XXXXXXX
DATABASE_URL=sqlite+aiosqlite:///./momo_bot.db
FREE_ANALYSES_PER_MONTH=2
APP_ENV=development
```

---

## 🛠️ Development

```bash
# Install
pip install -r requirements.txt

# Start server
python main.py

# Test locally
python scripts/simulate_whatsapp.py
```

Runs on `http://localhost:8000`

---

## 📄 License

MIT — See LICENSE

---

## 👨‍💻 Built By

**Muhammad Nsereko** — Kampala, Uganda 🇺🇬

---

**Made with ❤️ for African mobile money users.**
