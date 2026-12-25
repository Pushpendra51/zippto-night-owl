



"""Export dashboard data from zippto.duckdb and reconcile it with the verified results."""
from decimal import Decimal
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

LAUNCH = "TIMESTAMP '2026-09-28 00:00:00'"
GROSS_MARGIN, PACKAGING, STORE_NIGHT_COST = 0.22, 7.0, 2300.0
ORDERS = (DATA_DIR / "dashboard_orders.parquet").as_posix()
STORES = (DATA_DIR / "dashboard_store_nights.parquet").as_posix()
USERS = (DATA_DIR / "dashboard_experiment_users.parquet").as_posix()

con = duckdb.connect(str(DB_PATH), read_only=True)


def scalar(sql):
    value = con.execute(sql).fetchone()[0]
    return float(value) if isinstance(value, Decimal) else value


def city_sql(col):
    """Map known spellings to one name. An unknown value is kept, then rejected below."""
    return f"""CASE LOWER(TRIM({col}))
        WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
        WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
        WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
        ELSE {col} END"""


# ---------------- Pre-checks: stop rather than export wrong numbers ----------------
checks = {
    "duplicate store_id in stores":
        "SELECT COUNT(*) - COUNT(DISTINCT store_id) FROM stores",
    "duplicate customer_id in experiment_assignment":
        "SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM experiment_assignment",
    "duplicate hour in cost_rider_by_hour":
        "SELECT COUNT(*) - COUNT(DISTINCT hour) FROM cost_rider_by_hour",
    "duplicate delivered order_id":
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM orders WHERE status = 'DELIVERED'",
    "delivered orders with no rider cost for their hour": """
        SELECT COUNT(*) FROM orders o
        LEFT JOIN cost_rider_by_hour c ON EXTRACT(HOUR FROM o.created_at_ist) = c.hour
        WHERE o.status = 'DELIVERED' AND c.hour IS NULL""",
}
for name, sql in checks.items():
    if scalar(sql):
        raise SystemExit(f"STOPPED: {name}: {scalar(sql)}")

# Information only: these explain any gap between this export and business_analysis.sql
print("Delivered test orders (excluded here, NOT excluded by the SQL):",
      scalar("SELECT COUNT(*) FROM orders WHERE status = 'DELIVERED' AND is_test"))
print("Orders with more than one refund row (would inflate SQL Q2):",
      scalar("""SELECT COUNT(*) FROM (SELECT REGEXP_REPLACE(order_id, '-R$', '') AS id FROM orders
                WHERE status = 'REFUNDED' GROUP BY id HAVING COUNT(*) > 1)"""))
print("Delivered orders whose city differs from their store's city:",
      scalar(f"""SELECT COUNT(*) FROM orders o JOIN stores s USING (store_id)
                 WHERE o.status = 'DELIVERED' AND {city_sql('o.city')} <> {city_sql('s.city')}"""))

# ---------------- Orders: all 16 weeks, one row per delivered order ----------------
# City comes from the order, as in business_analysis.sql
con.execute(f"""
COPY (
    WITH refunds AS (               -- one row per original order, so the join cannot duplicate
        SELECT REGEXP_REPLACE(order_id, '-R$', '') AS order_id, SUM(gmv) AS refund_gmv
        FROM orders WHERE status = 'REFUNDED' GROUP BY 1
    ),
    base AS (
        SELECT o.order_id, o.customer_id, o.store_id, {city_sql('o.city')} AS city,
               o.created_at_ist, CAST(o.created_at_ist AS DATE) AS order_date,
               EXTRACT(HOUR FROM o.created_at_ist)::INTEGER AS order_hour,
               o.gmv, o.discount, o.delivery_fee,
               COALESCE(r.refund_gmv, 0) AS refund_gmv,
               o.promised_minutes, o.delivered_minutes,
               COALESCE(a.experiment_group, 'not_assigned') AS experiment_group,
               c.rider_cost_per_order AS rider_cost
        FROM orders o
        LEFT JOIN refunds r ON o.order_id = r.order_id
        LEFT JOIN experiment_assignment a ON o.customer_id = a.customer_id
        LEFT JOIN cost_rider_by_hour c ON EXTRACT(HOUR FROM o.created_at_ist) = c.hour
        WHERE o.status = 'DELIVERED' AND o.is_test = FALSE
    )
    SELECT *,
        CASE WHEN order_hour < 4 THEN 'Night' ELSE 'Day' END AS hour_band,
        gmv - discount + refund_gmv AS net_order_value,
        {GROSS_MARGIN} * (gmv - discount + refund_gmv) + delivery_fee AS net_revenue,
        {PACKAGING}::DOUBLE AS packaging_cost,
        COALESCE({GROSS_MARGIN} * (gmv - discount + refund_gmv) + delivery_fee, 0)
            - rider_cost - {PACKAGING} AS contribution_before_store
    FROM base
) TO '{ORDERS}' (FORMAT PARQUET)
""")

# ---------------- Store-nights: fixed cost lives ONLY here, so it is counted once ----------------
con.execute(f"""
COPY (
    WITH calendar AS (
        SELECT CAST(d AS DATE) AS night_date
        FROM generate_series(DATE '2026-09-28',
             (SELECT MAX(order_date) FROM '{ORDERS}'), INTERVAL 1 DAY) AS t(d)
    ),
    night AS (
        SELECT store_id, order_date, COUNT(*) AS night_orders
        FROM '{ORDERS}' WHERE order_hour < 4 GROUP BY 1, 2
    )
    SELECT s.store_id, {city_sql('s.city')} AS city, c.night_date,
           COALESCE(n.night_orders, 0) AS night_orders, {STORE_NIGHT_COST}::DOUBLE AS store_night_cost
    FROM stores s
    CROSS JOIN calendar c
    LEFT JOIN night n ON n.store_id = s.store_id AND n.order_date = c.night_date
    WHERE s.night_enabled = TRUE
) TO '{STORES}' (FORMAT PARQUET)
""")

# ---------------- Experiment: every assigned user, including those who never ordered ----------------
con.execute(f"""COPY (SELECT customer_id, experiment_group FROM experiment_assignment)
                TO '{USERS}' (FORMAT PARQUET)""")

cities = [r[0] for r in con.execute(
    f"SELECT city FROM '{ORDERS}' UNION SELECT city FROM '{STORES}'").fetchall()]
unknown = [c for c in cities if c not in ("Bengaluru", "Mumbai", "Gurugram", "Hyderabad")]
if unknown:
    raise SystemExit(f"STOPPED: unmapped city values {unknown}. Add them to city_sql().")

# ---------------- Reconciliation: reported, never forced ----------------
since = f"'{ORDERS}' WHERE created_at_ist >= {LAUNCH}"
night, day = f"{since} AND hour_band = 'Night'", f"{since} AND hour_band = 'Day'"
store_cost = scalar(f"SELECT SUM(store_night_cost) FROM '{STORES}'")
night_cm = scalar(f"SELECT SUM(contribution_before_store) FROM {night}") - store_cost
on_time = "100.0 * COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes) / COUNT(*)"
per_user = dict((r[0], r[1:]) for r in con.execute(f"""
    WITH n AS (SELECT customer_id, COUNT(*) AS orders, SUM(contribution_before_store) AS cm,
                      SUM(contribution_before_store - {GROSS_MARGIN} * refund_gmv) AS cm_no_refunds
               FROM {night} GROUP BY 1)
    SELECT u.experiment_group, COUNT(*), AVG(COALESCE(n.orders, 0)), AVG(COALESCE(n.cm, 0)),
           AVG(COALESCE(n.cm_no_refunds, 0))
    FROM '{USERS}' u LEFT JOIN n USING (customer_id) GROUP BY 1""").fetchall())

rows = [
    ("Delivered orders (16 weeks)", 316981, scalar(f"SELECT COUNT(*) FROM '{ORDERS}'")),
    ("Night orders", 29343, scalar(f"SELECT COUNT(*) FROM {night}")),
    ("Night share %", 16.89, scalar(f"SELECT 100.0 * AVG((hour_band = 'Night')::INT) FROM {since}")),
    ("Night AOV", 475.08, scalar(f"SELECT AVG(gmv) FROM {night}")),
    ("Day AOV", 575.30, scalar(f"SELECT AVG(gmv) FROM {day}")),
    ("Night on-time %", 80.31, scalar(f"SELECT {on_time} FROM {night}")),
    ("Day on-time %", 66.58, scalar(f"SELECT {on_time} FROM {day}")),
    ("Night store cost", 2060800, store_cost),
    ("Night contribution", -714893.05, night_cm),
    ("Night CM per order", -24.36, night_cm / max(scalar(f"SELECT COUNT(*) FROM {night}"), 1)),
    ("Day CM per order", 94.88, scalar(f"SELECT AVG(contribution_before_store) FROM {day}")),
]
for group, users, orders, cm in (("control", 20902, 0.6501, 40.30), ("free_delivery", 21098, 0.7467, 27.82)):
    got = per_user.get(group, (0, 0, 0, 0))
    rows += [(f"{group}: assigned users", users, got[0]),
             (f"{group}: night orders/user", orders, got[1]),
             (f"{group}: CM/user (with refunds)", cm, got[2]),
             (f"{group}: CM/user (no refunds)", cm, got[3])]

print(f"\n{'Metric':38}{'Verified':>15}{'Exported':>15}  Result")
for name, expected, actual in rows:
    actual = float(actual or 0)
    tolerance = 0.00006 if "orders/user" in name else 0.006
    print(f"{name:38}{expected:>15,.4f}{actual:>15,.4f}  "
          f"{'MATCH' if abs(actual - expected) <= tolerance else 'DIFFERS'}")

con.close()
print("\nExported 3 files to", DATA_DIR)
