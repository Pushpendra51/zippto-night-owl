import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
SELECT
    a.experiment_group,
    COUNT(*) AS night_orders,
    ROUND(AVG(o.delivery_fee), 2) AS avg_delivery_fee,
    ROUND(SUM(o.delivery_fee), 2) AS total_delivery_fee,
    ROUND(AVG(o.gmv), 2) AS avg_gmv,
    ROUND(AVG(o.discount), 2) AS avg_discount
FROM experiment_assignment a
JOIN orders o ON a.customer_id = o.customer_id
WHERE o.status = 'DELIVERED'
  AND o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
  AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
GROUP BY a.experiment_group
ORDER BY a.experiment_group
"""

result = con.execute(query).fetchdf()
print("\nDELIVERY FEE COMPARISON")
print(result.to_string(index=False))

con.close()