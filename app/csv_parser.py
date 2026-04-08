"""
csv_parser.py — Deterministic CSV parsing. No AI involved here.
Handles MTN MoMo, Airtel Money, M-Pesa, Wave, Chipper Cash formats.
"""

import csv, io, re
from typing import Optional

COLUMN_ALIASES = {
    "date":        ["date","transaction date","trans date","datetime","time","created at","transaction_date","valuedate"],
    "amount":      ["amount","transaction amount","trans amount","value","paid amount","amount (ugx)","amount (kes)","amount (ghs)","amount (ngn)","debit","credit","transaction_amount"],
    "direction":   ["type","transaction type","trans type","dr/cr","debit/credit","transaction_type","category"],
    "description": ["description","narration","details","remarks","transaction details","memo","particulars","recipient","sender","transaction_description"],
    "recipient":   ["recipient","recipient name","to","payee","beneficiary","receiver","party"],
    "balance":     ["balance","running balance","account balance","closing balance"],
}

INCOMING_KEYWORDS = ["received","credit","deposit","incoming","transfer in","payment received","cash in","cr","credited","refund"]
OUTGOING_KEYWORDS = ["sent","debit","withdrawal","outgoing","transfer out","payment","cash out","dr","debited","charge","fee","purchase","buy","paid"]

def _find_column(headers, field):
    aliases = COLUMN_ALIASES.get(field, [])
    headers_lower = {h.lower().strip(): h for h in headers}
    for alias in aliases:
        if alias.lower() in headers_lower:
            return headers_lower[alias.lower()]
    return None

def _clean_amount(raw):
    if not raw: return 0.0
    cleaned = re.sub(r'[^\d.,\-()]', '', raw.strip())
    if cleaned.startswith('(') and cleaned.endswith(')'):
        cleaned = '-' + cleaned[1:-1]
    if re.match(r'^\d{1,3}(\.\d{3})+(,\d{2})?$', cleaned):
        cleaned = cleaned.replace('.', '').replace(',', '.')
    else:
        cleaned = cleaned.replace(',', '')
    try:
        return abs(float(cleaned))
    except ValueError:
        return 0.0

def _detect_direction(row, direction_col, description_col, amount_raw):
    if direction_col and row.get(direction_col):
        val = row[direction_col].lower().strip()
        if any(kw in val for kw in INCOMING_KEYWORDS): return "in"
        if any(kw in val for kw in OUTGOING_KEYWORDS): return "out"
    if description_col and row.get(description_col):
        desc = row[description_col].lower()
        if any(kw in desc for kw in INCOMING_KEYWORDS): return "in"
        if any(kw in desc for kw in OUTGOING_KEYWORDS): return "out"
    if amount_raw and '-' in amount_raw: return "out"
    return "out"

def _detect_delimiter(sample):
    if sample.count('\t') > sample.count(',') and sample.count('\t') > sample.count(';'): return '\t'
    if sample.count(';') > sample.count(','): return ';'
    return ','

def parse_momo_csv(file_content):
    result = {"transactions": [], "total_in": 0.0, "total_out": 0.0,
              "transaction_count": 0, "currency_hint": "", "errors": []}
    try:
        sample = file_content[:2048]
        delimiter = _detect_delimiter(sample)
        for currency, pattern in {"UGX": r'\bUGX\b|ugx|Ugandan', "KES": r'\bKES\b|M-Pesa|MPESA',
                                   "GHS": r'\bGHS\b|Ghanaian', "NGN": r'\bNGN\b|Naira', "TZS": r'\bTZS\b'}.items():
            if re.search(pattern, sample, re.IGNORECASE):
                result["currency_hint"] = currency; break

        reader = csv.DictReader(io.StringIO(file_content), delimiter=delimiter)
        if not reader.fieldnames:
            result["errors"].append("Could not read column headers."); return result

        headers = list(reader.fieldnames)
        date_col        = _find_column(headers, "date")
        amount_col      = _find_column(headers, "amount")
        direction_col   = _find_column(headers, "direction")
        description_col = _find_column(headers, "description")
        recipient_col   = _find_column(headers, "recipient")
        balance_col     = _find_column(headers, "balance")

        # Detect split debit/credit columns (Airtel Money, some M-Pesa formats)
        debit_col  = _find_column(headers, "debit_only")  or next((h for h in headers if h.lower().strip() == "debit"),  None)
        credit_col = _find_column(headers, "credit_only") or next((h for h in headers if h.lower().strip() == "credit"), None)
        has_split_cols = (debit_col and credit_col and debit_col != credit_col)

        if not amount_col and not has_split_cols:
            result["errors"].append(f"No amount column found. Columns: {', '.join(headers)}"); return result

        for row_num, row in enumerate(reader, start=2):
            try:
                if has_split_cols:
                    # Handle separate Debit / Credit columns
                    debit_raw  = row.get(debit_col,  "").strip()
                    credit_raw = row.get(credit_col, "").strip()
                    debit_amt  = _clean_amount(debit_raw)
                    credit_amt = _clean_amount(credit_raw)
                    if debit_amt == 0.0 and credit_amt == 0.0:
                        continue
                    if credit_amt > 0:
                        amount, direction, amount_raw = credit_amt, "in",  credit_raw
                    else:
                        amount, direction, amount_raw = debit_amt,  "out", debit_raw
                else:
                    amount_raw = row.get(amount_col, "").strip()
                    if not amount_raw: continue
                    amount = _clean_amount(amount_raw)
                    if amount == 0.0: continue
                    direction = _detect_direction(row, direction_col, description_col, amount_raw)
                result["transactions"].append({
                    "row": row_num,
                    "date":        row.get(date_col, "").strip() if date_col else "",
                    "amount":      amount,
                    "direction":   direction,
                    "description": row.get(description_col, "").strip() if description_col else "",
                    "recipient":   row.get(recipient_col, "").strip() if recipient_col else "",
                    "balance":     row.get(balance_col, "").strip() if balance_col else "",
                })
                result["transaction_count"] += 1
                if direction == "in": result["total_in"] += amount
                else:                 result["total_out"] += amount
            except Exception as e:
                result["errors"].append(f"Row {row_num}: {e}"); continue
    except Exception as e:
        result["errors"].append(f"Parse failed: {e}")

    result["total_in"]  = round(result["total_in"],  2)
    result["total_out"] = round(result["total_out"], 2)
    return result

def format_parsed_data_for_ai(parsed, filename=""):
    lines = []
    if filename: lines.append(f"FILE: {filename}")
    c = f" {parsed.get('currency_hint','')}" if parsed.get('currency_hint') else ""
    net = parsed['total_in'] - parsed['total_out']
    lines += [
        f"TOTAL TRANSACTIONS: {parsed['transaction_count']}",
        f"TOTAL MONEY IN:  {parsed['total_in']:,.0f}{c}",
        f"TOTAL MONEY OUT: {parsed['total_out']:,.0f}{c}",
        f"NET:             {net:+,.0f}{c}", "",
        "TRANSACTION LIST:",
        "(date | direction | amount | description)",
        "─" * 60,
    ]
    for tx in parsed["transactions"]:
        desc     = tx["description"] or tx["recipient"] or "No description"
        date_str = tx["date"][:10] if tx["date"] else "No date"
        dir_lbl  = "IN  " if tx["direction"] == "in" else "OUT "
        lines.append(f"{date_str} | {dir_lbl} | {tx['amount']:>15,.0f}{c} | {desc}")
    if parsed.get("errors"):
        lines += ["", "PARSING NOTES:"] + [f"  - {e}" for e in parsed["errors"]]
    return "\n".join(lines)
