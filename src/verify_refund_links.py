
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH refunds AS (
    SELECT
        order_id,
        REGEXP_REPLACE(order_id, '-R$', '') AS original_order_id,
        gmv AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
)
SELECT
    COUNT(*) AS refund_rows,
    COUNT(d.order_id) AS matched_orders,
    COUNT(*) - COUNT(d.order_id) AS unmatched_refunds,
    SUM(r.refund_gmv) AS total_refund_gmv
FROM refunds r
LEFT JOIN orders d
    ON r.original_order_id = d.order_id
   AND d.status = 'DELIVERED'
"""

print(con.execute(query).df().to_string(index=False))
con.close()
