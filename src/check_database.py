
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

print("DATABASE VERIFICATION")
print("=" * 40)

tables = con.execute("SHOW TABLES").fetchall()

for (table,) in tables:
    count = con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count:,} rows")

print("\nQ1: TOTAL DELIVERED ORDERS")

result = con.execute("""
    SELECT COUNT(*) AS delivered_orders
    FROM orders
    WHERE status = 'DELIVERED'
""").fetchone()

print("Delivered orders:", f"{result[0]:,}")

con.close()
