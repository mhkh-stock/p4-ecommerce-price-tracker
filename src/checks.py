"""P4 data-quality checks as code. Run: python3 src/checks.py
Exits non-zero if any check fails. All checks must pass before delivery.

Checks 1-10 cover the database; check 11 cross-checks the Excel
deliverable against it — the sheet must hold exactly the latest
snapshot's 1,000 books (a missing date filter once rebuilt it with
every book twice, which the database checks alone could not see).
"""
import sqlite3
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "price_history.db"
if not DB.exists():
    print("data/processed/price_history.db not found — the database is "
          "generated locally and is not bundled in the repo. Run "
          "`python3 src/scrape_prices.py` first (it creates the DB with "
          "a snapshot dated today; the pinned counts below describe the "
          "31 Oct + 7 Nov 2026 sample snapshots, so update them after a "
          "fresh scrape).")
    sys.exit(1)
con = sqlite3.connect(DB)
fails = []


def check(name, sql, expect):
    got = con.execute(sql).fetchone()[0]
    ok = got == expect
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got}, expected {expect}")
    if not ok:
        fails.append(name)


check("books = 1000", "SELECT COUNT(*) FROM books", 1000)
check("snapshots = 2000 (1000 books x 2 snapshot dates)",
      "SELECT COUNT(*) FROM price_snapshots", 2000)
check("exactly two snapshot dates",
      "SELECT COUNT(DISTINCT snapshot_date) FROM price_snapshots", 2)
check("1000 rows per snapshot date",
      "SELECT COUNT(*) FROM (SELECT snapshot_date FROM price_snapshots "
      "GROUP BY snapshot_date HAVING COUNT(*) != 1000)", 0)
check("categories = 50", "SELECT COUNT(DISTINCT category) FROM books", 50)
check("no null/zero prices",
      "SELECT COUNT(*) FROM price_snapshots WHERE price_gbp IS NULL OR price_gbp <= 0", 0)
check("no missing ratings",
      "SELECT COUNT(*) FROM price_snapshots WHERE rating IS NULL OR rating NOT BETWEEN 1 AND 5", 0)
check("every snapshot has a book row",
      "SELECT COUNT(*) FROM price_snapshots s LEFT JOIN books b ON b.book_url=s.book_url WHERE b.book_url IS NULL", 0)
check("every book URL is a catalogue URL",
      "SELECT COUNT(*) FROM books WHERE book_url NOT LIKE '%/catalogue/%'", 0)
check("no duplicate book URLs",
      "SELECT COUNT(*) - COUNT(DISTINCT book_url) FROM books", 0)
latest = con.execute("SELECT MAX(snapshot_date) FROM price_snapshots").fetchone()[0]
wb = load_workbook(ROOT / "outputs" / "price-comparison_SAMPLE.xlsx")
ws = wb["Comparison"]
n_rows = sum(1 for r in ws.iter_rows(min_row=2, values_only=True) if r[0] is not None)
sheet_date = str(wb["Summary"]["B1"].value)
ok = n_rows == 1000 and sheet_date == latest
print(f"{'PASS' if ok else 'FAIL'}  excel sheet = latest snapshot only: "
      f"got {n_rows} rows dated {sheet_date}, expected 1000 rows dated {latest}")
if not ok:
    fails.append("excel sheet = latest snapshot only")
con.close()
print("ALL CHECKS PASSED" if not fails else f"{len(fails)} CHECK(S) FAILED")
sys.exit(1 if fails else 0)
