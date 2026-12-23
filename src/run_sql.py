
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

print("DATABASE TABLES")
print(con.execute("SHOW TABLES").df())

print("\nQ1 RESULT")
print(con.execute("""
    SELECT COUNT(*) AS delivered_orders
    FROM orders
    WHERE status = 'DELIVERED'
""").df())

con.close()

