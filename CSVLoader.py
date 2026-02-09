import os
import glob
import csv
import pyodbc

# ---------------------------
# CONFIG
# ---------------------------
CSV_DIR = r"C:\path\to\csvs"
RECURSIVE = False
TABLE_NAME = "dbo.YourTable"
BATCH_SIZE = 5000   # rows per insert batch

SERVER = "YOURSERVER"
DATABASE = "YOURDB"
DRIVER = "ODBC Driver 17 for SQL Server"

# ---------------------------
# Helpers
# ---------------------------
def get_files(folder, recursive):
    pattern = "**/*.csv" if recursive else "*.csv"
    return glob.glob(os.path.join(folder, pattern), recursive=recursive)

def make_connection():
    conn_str = (
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    conn = pyodbc.connect(conn_str)
    return conn

# ---------------------------
# Main Loader
# ---------------------------
def load_csv_files():
    files = sorted(get_files(CSV_DIR, RECURSIVE))
    if not files:
        raise Exception("No CSV files found")

    conn = make_connection()
    cursor = conn.cursor()

    # VERY IMPORTANT FOR SPEED
    cursor.fast_executemany = True

    total_rows = 0
    insert_sql = None

    for file_index, file_path in enumerate(files, start=1):
        print(f"[{file_index}/{len(files)}] Loading {file_path}")

        with open(file_path, newline='', encoding="utf-8") as f:
            reader = csv.reader(
                f,
                delimiter=',',
                quotechar='"'
            )

            header = next(reader)

            # Build INSERT statement once
            if insert_sql is None:
                columns = ",".join([f"[{c.strip()}]" for c in header])
                placeholders = ",".join(["?"] * len(header))
                insert_sql = f"INSERT INTO {TABLE_NAME} ({columns}) VALUES ({placeholders})"

            batch = []

            for row in reader:
                batch.append(row)

                if len(batch) >= BATCH_SIZE:
                    cursor.executemany(insert_sql, batch)
                    conn.commit()
                    total_rows += len(batch)
                    batch.clear()

            # Final batch
            if batch:
                cursor.executemany(insert_sql, batch)
                conn.commit()
                total_rows += len(batch)

    conn.close()
    print(f"Done. Loaded {total_rows:,} rows")

# ---------------------------
if __name__ == "__main__":
    load_csv_files()
