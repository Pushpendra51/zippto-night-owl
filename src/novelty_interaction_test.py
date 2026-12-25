
import duckdb
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "zippto.duckdb"

query = """
WITH weeks AS (
    SELECT *
    FROM generate_series(
        DATE '2026-09-28',
        DATE '2026-11-16',
        INTERVAL '7 days'
    ) AS t(week_start)
),
customer_week AS (
    SELECT
        a.customer_id,
        a.experiment_group,
        w.week_start,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment a
    CROSS JOIN weeks w
    LEFT JOIN orders o
        ON o.customer_id = a.customer_id
       AND o.status = 'DELIVERED'
       AND o.created_at_ist >= w.week_start
       AND o.created_at_ist < w.week_start + INTERVAL '7 days'
       AND EXTRACT(HOUR FROM o.created_at_ist) BETWEEN 0 AND 3
    GROUP BY
        a.customer_id,
        a.experiment_group,
        w.week_start
)
SELECT *
FROM customer_week
ORDER BY customer_id, week_start
"""

con = duckdb.connect(str(DB_PATH), read_only=True)
df = con.execute(query).fetchdf()
con.close()

df["treatment"] = (
    df["experiment_group"] == "free_delivery"
).astype(int)

df["week_start"] = pd.to_datetime(
    df["week_start"]
).dt.strftime("%Y-%m-%d")

print("CUSTOMER-WEEK OBSERVATIONS:", len(df))
print("UNIQUE CUSTOMERS:", df["customer_id"].nunique())
print("WEEKS:", df["week_start"].nunique())

# Poisson GEE accounts for repeated weekly observations
# from the same customer and uses robust standard errors.
model = smf.gee(
    formula="night_orders ~ treatment * C(week_start)",
    groups="customer_id",
    data=df,
    family=sm.families.Poisson(),
    cov_struct=sm.cov_struct.Exchangeable()
)

result = model.fit()

print("\nPOISSON GEE MODEL")
print(result.summary())

print("\nTERM-LEVEL WALD TESTS")
term_tests = result.wald_test_terms()
print(term_tests)

print("\nINTERACTION INTERPRETATION")
interaction_row = [
    term for term in term_tests.table.index
    if "treatment:C(week_start)" in str(term)
]

if interaction_row:
    row = term_tests.table.loc[interaction_row[0]]
    p_value = float(row["pvalue"])

    print("Treatment-by-week interaction p-value:", p_value)

    if p_value < 0.05:
        print(
            "Conclusion: The treatment effect changed "
            "significantly across the observed weeks."
        )
    else:
        print(
            "Conclusion: There is insufficient statistical "
            "evidence that the treatment effect changed "
            "across the observed weeks."
        )
else:
    print("Could not identify the interaction test row.")
