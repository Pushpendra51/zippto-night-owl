
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
WITH delivered AS (
    SELECT order_id, city, gmv
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
refunds AS (
    SELECT
        REGEXP_REPLACE(order_id, '-R$', '') AS original_order_id,
        gmv AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
)
SELECT
    d.city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(d.gmv), 2) AS gross_gmv,
    ROUND(COALESCE(SUM(r.refund_gmv), 0), 2) AS refund_gmv,
    ROUND(
        SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0),
        2
    ) AS net_gmv
FROM delivered d
LEFT JOIN refunds r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;
"""

print("Q2: NET GMV BY CITY SINCE LAUNCH")
print("=" * 65)
print(con.execute(query).df().to_string(index=False))

con.close()
