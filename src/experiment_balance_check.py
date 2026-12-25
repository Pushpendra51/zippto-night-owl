
import duckdb
import pandas as pd
from scipy.stats import chi2_contingency
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)

# Compare customers using information available before assignment.
df = con.execute("""
    WITH pre_orders AS (
        SELECT
            customer_id,
            COUNT(*) AS pre_orders
        FROM orders
        WHERE CAST(created_at_ist AS TIMESTAMP) < TIMESTAMP '2026-09-28 00:00:00'
          AND status = 'DELIVERED'
        GROUP BY customer_id
    )
    SELECT
        e.customer_id,
        e.experiment_group,
        c.city,
        TRY_CAST(c.signup_date AS DATE) AS signup_date,
        COALESCE(p.pre_orders, 0) AS pre_orders
    FROM experiment_assignment e
    LEFT JOIN customers c
        ON e.customer_id = c.customer_id
    LEFT JOIN pre_orders p
        ON e.customer_id = p.customer_id
""").df()

con.close()

df["city"] = (
    df["city"].astype("string").str.strip().str.lower()
    .replace({
        "bangalore": "bengaluru",
        "blr": "bengaluru",
        "bombay": "mumbai",
        "gurgaon": "gurugram",
        "hyd": "hyderabad"
    })
)

df["signup_tenure_days"] = (
    pd.Timestamp("2026-09-28") - pd.to_datetime(df["signup_date"])
).dt.days

control = df[df["experiment_group"] == "control"]
treatment = df[df["experiment_group"] == "free_delivery"]

def smd(a, b):
    a = pd.to_numeric(a, errors="coerce").dropna()
    b = pd.to_numeric(b, errors="coerce").dropna()

    pooled = ((a.var() + b.var()) / 2) ** 0.5

    if pooled == 0 or pd.isna(pooled):
        return 0.0

    return (a.mean() - b.mean()) / pooled

print("\nGROUP SIZES")
print(df["experiment_group"].value_counts())

print("\nNUMERIC BASELINE BALANCE")
for col in ["signup_tenure_days", "pre_orders"]:
    print(f"\n{col}")
    print("Control mean:", round(control[col].mean(), 3))
    print("Free delivery mean:", round(treatment[col].mean(), 3))
    print("Standardised mean difference:", round(smd(control[col], treatment[col]), 4))

print("\nCITY BALANCE")
city_table = pd.crosstab(df["city"], df["experiment_group"])
print(city_table)

chi2, p_value, dof, expected = chi2_contingency(city_table)
print("City chi-square p-value:", round(p_value, 6))

print("\nINTERPRETATION GUIDE")
print("Absolute SMD below 0.10 generally indicates good balance.")
print("A city p-value below 0.05 suggests a possible group imbalance.")
print("These checks assess observed balance; they do not prove random assignment.")
