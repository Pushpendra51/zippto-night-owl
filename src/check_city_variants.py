
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data" / "raw" / "orders.csv")

mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

normalised = df["city"].astype(str).str.strip().str.lower().map(mapping)

affected = df["city"].astype(str) != normalised

print("TOTAL RAW ORDER ROWS:", len(df))
print("ROWS REQUIRING CITY NORMALISATION:", int(affected.sum()))

print("\nRAW CITY VALUES AND COUNTS:")
print(df["city"].value_counts(dropna=False).to_string())

print("\nSTANDARDISED CITY COUNTS:")
print(normalised.value_counts(dropna=False).to_string())
