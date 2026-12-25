import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
orders_file = ROOT / "data" / "raw" / "orders.csv"

orders = pd.read_csv(orders_file)

utc_rows = (orders["source_system"] == "legacy_pos").sum()

print("Q11: RAW ROWS WITH UTC TIMESTAMPS")
print("=" * 50)
print(f"Total raw order rows: {len(orders)}")
print(f"Rows with UTC timestamps: {utc_rows}")
print(f"Rows with IST timestamps: {(orders['source_system'] == 'app').sum()}")