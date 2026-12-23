
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

print("REFUND DATA INVESTIGATION")
print("=" * 50)

print("\n1. Refund record examples:")

print(con.execute("""
    SELECT
        order_id,
        customer_id,
        city,
        created_at_ist,
        status,
        gmv,
        discount,
        delivery_fee
    FROM orders
    WHERE status = 'REFUNDED'
    LIMIT 10
""").df().to_string(index=False))

print("\n2. Refund GMV summary:")

print(con.execute("""
    SELECT
        COUNT(*) AS refund_rows,
        SUM(gmv) AS total_refund_gmv,
        MIN(gmv) AS minimum_refund,
        MAX(gmv) AS maximum_refund
    FROM orders
    WHERE status = 'REFUNDED'
""").df().to_string(index=False))

print("\n3. Refund rows linked to delivered orders:")

print(con.execute("""
    SELECT COUNT(*)
    FROM orders r
    INNER JOIN orders d
        ON r.order_id = d.order_id
    WHERE r.status = 'REFUNDED'
      AND d.status = 'DELIVERED'
""").fetchone()[0])

con.close()
