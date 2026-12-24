
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

query = """
WITH launch_period AS (
    SELECT
        DATE '2026-09-28' AS start_date,
        MAX(CAST(created_at_ist AS DATE)) AS end_date
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
store_night_check AS (
    SELECT
        COUNT(*) AS store_nights
    FROM stores s
    CROSS JOIN launch_period p
    CROSS JOIN generate_series(
        p.start_date,
        p.end_date,
        INTERVAL 1 DAY
    ) AS calendar(night_date)
    WHERE s.night_enabled = TRUE
)
SELECT
    (SELECT COUNT(*)
     FROM stores
     WHERE night_enabled = TRUE) AS night_enabled_stores,
    start_date,
    end_date,
    end_date - start_date + 1 AS calendar_nights,
    store_nights,
    store_nights * 2300 AS expected_store_cost
FROM launch_period
CROSS JOIN store_night_check;
"""

print("Q6: NIGHT STORE COST VALIDATION")
print("=" * 50)
print(con.execute(query).df().to_string(index=False))

con.close()
