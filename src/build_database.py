
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

DB_PATH = ROOT / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH))

files = {
    "orders": PROCESSED / "cleaned_all_orders.csv",
    "customers": RAW / "customers.csv",
    "stores": RAW / "stores.csv",
    "riders": RAW / "riders.csv",
    "experiment_assignment": RAW / "experiment_assignment.csv",
    "cost_rider_by_hour": RAW / "cost_rider_by_hour.csv"
}

for table, file_path in files.items():
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * FROM read_csv_auto(?)
        """,
        [str(file_path)]
    )

    count = con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count:,} rows")

con.close()

print("\nDatabase created successfully!")
print("Location:", DB_PATH)
