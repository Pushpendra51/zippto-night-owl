
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
audit_file = ROOT / "reports" / "data_quality_audit.json"

with open(audit_file, "r", encoding="utf-8") as file:
    audit = json.load(file)

exact_duplicates = audit["exact_duplicate_rows"]
total_duplicate_rows = audit["repeated_order_id_rows"]

# Repeated order-ID rows already include the exact duplicates.
additional_duplicate_rows = total_duplicate_rows - exact_duplicates

print("Q10: DUPLICATE ORDER ROWS REMOVED")
print("=" * 50)
print(f"Exact duplicate rows: {exact_duplicates}")
print(f"Additional duplicate rows: {additional_duplicate_rows}")
print(f"Total duplicate rows removed: {total_duplicate_rows}")
