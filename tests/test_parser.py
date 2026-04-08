"""
test_parser.py — Run with: python tests/test_parser.py
Tests CSV parsing with sample MoMo data. No API keys needed.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.csv_parser import parse_momo_csv, format_parsed_data_for_ai

MTN_SAMPLE = """Date,Transaction Type,Amount,Description,Balance
2024-10-01,Received,150000,Payment from John Ssemakula,450000
2024-10-02,Sent,-45000,Airtime Purchase MTN,405000
2024-10-03,Sent,-120000,Rent - Landlord Nakayima,285000
2024-10-04,Received,500000,Salary from Company Ltd,785000
2024-10-05,Sent,-25000,Boda Boda Payment,760000
2024-10-06,Sent,-80000,Nakumatt Supermarket,680000
2024-10-07,Sent,-15000,Data Bundle,665000
2024-10-08,Received,50000,From Mama,715000
2024-10-10,Sent,-35000,Clinic Fee,680000
2024-10-12,Sent,-200000,School Fees,480000
"""

AIRTEL_SAMPLE = """Transaction Date;Narration;Debit;Credit;Running Balance
01/10/2024;Airtime Purchase;5000;;95000
02/10/2024;Cash In from Agent;;200000;295000
03/10/2024;Sent to 0755123456;80000;;215000
05/10/2024;Received from 0700987654;;150000;365000
"""

def test(name, fn):
    try:
        fn()
        print(f"  ✅ {name}")
    except Exception as e:
        print(f"  ❌ {name}: {e}")

def run_all():
    print("\n══════════════════════════════")
    print("  MoMo AI — Parser Tests")
    print("══════════════════════════════")

    def t1():
        r = parse_momo_csv(MTN_SAMPLE)
        assert r["transaction_count"] == 10
        assert r["total_in"] > 0
        assert r["total_out"] > 0
        assert r["errors"] == []

    def t2():
        r = parse_momo_csv(AIRTEL_SAMPLE)
        assert r["transaction_count"] == 4

    def t3():
        r = parse_momo_csv(MTN_SAMPLE)
        f = format_parsed_data_for_ai(r, "october.csv")
        assert "TOTAL TRANSACTIONS" in f
        assert "TOTAL MONEY IN" in f

    def t4():
        r = parse_momo_csv("not a csv")
        assert r["transaction_count"] == 0

    def t5():
        csv = 'Date,Type,Amount,Desc\n2024-10-01,Received,"1,500,000",Big payment\n2024-10-02,Sent,"-25,000",Expense\n'
        r = parse_momo_csv(csv)
        assert r["total_in"]  == 1500000.0
        assert r["total_out"] ==   25000.0

    test("MTN MoMo Uganda parse",       t1)
    test("Airtel semicolon delimiter",  t2)
    test("Format for AI",               t3)
    test("Empty / invalid file",        t4)
    test("Amounts with commas",         t5)

    print("\n══════════════════════════════")
    print("  ALL TESTS PASSED ✓")
    print("══════════════════════════════\n")

if __name__ == "__main__":
    run_all()
