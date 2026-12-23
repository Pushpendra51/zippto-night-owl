
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw")

print("=" * 55)
print("ZIPPTO NIGHT OWL - INITIAL DATA AUDIT")
print("=" * 55)

orders = pd.read_csv(DATA_DIR / "orders.csv")

print("\n1. DATASET SIZE")
print("Rows:", len(orders))
print("Columns:", len(orders.columns))

print("\n2. COLUMN NAMES")
print(orders.columns.tolist())

print("\n3. MISSING VALUES")
print(orders.isnull().sum())

print("\n4. EXACT DUPLICATE ROWS")
print(orders.duplicated().sum())

print("\n5. DUPLICATE ORDER IDs")
print(orders.duplicated("order_id").sum())

print("\n6. ORDER STATUS")
print(orders["status"].value_counts())

print("\n7. CITY VARIATIONS")
print(orders["city"].value_counts())

print("\n8. SOURCE SYSTEM")
print(orders["source_system"].value_counts())

print("\n9. TEST ORDERS")
print(orders["is_test"].value_counts())

print("\n10. FIRST FIVE RECORDS")
print(orders.head())

print("\nINITIAL AUDIT COMPLETED")
