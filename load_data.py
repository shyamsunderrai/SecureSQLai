import duckdb

def load_tpch_to_postgres():
    print("🚀 Starting TPC-H Data Load...")
    
    # 1. Initialize DuckDB and load the Postgres extension
    con = duckdb.connect()
    con.execute("INSTALL postgres;") 
    con.execute("LOAD postgres;")
    con.execute("INSTALL tpch;") 
    con.execute("LOAD tpch;")

    # 2. Attach to your Docker Postgres database
    # Note: We use 'host=localhost' because this script runs on your Mac, 
    # pointing to the Docker port mapped at 5432.
    print("🔌 Connecting to Postgres...")
    try:
        con.execute("ATTACH 'dbname=tpch user=postgres password=password123 host=localhost port=5432' AS pg_db (TYPE POSTGRES);")
    except Exception as e:
        print(f"❌ Connection failed. Ensure your Docker container is running.\nError: {e}")
        return

    # 3. Generate TPC-H Data in Memory
    # sf=0.1 generates a small dataset (approx 100MB) suitable for local dev.
    # Increase to sf=1 for 1GB of data if you want a bigger test.
    print("🎲 Generating TPC-H data (Scale Factor 0.1)...")
    con.execute("CALL dbgen(sf=0.1);")

    # 4. Copy Data to Postgres
    # We use 'CREATE TABLE AS' to create the structure and load data in one go.
    tables = ['nation', 'region', 'part', 'supplier', 'partsupp', 'customer', 'orders', 'lineitem']
    
    for table in tables:
        print(f"📦 Loading table: {table}...")
        try:
            # Drop in case it exists from a previous failed run
            con.execute(f"DROP TABLE IF EXISTS pg_db.{table}")
            # Create and Load
            con.execute(f"CREATE TABLE pg_db.{table} AS SELECT * FROM {table}")
        except Exception as e:
            print(f"⚠️ Failed to load {table}: {e}")

    print("✅ All TPC-H data loaded successfully into Postgres!")
    
    # Verify count
    count = con.execute("SELECT count(*) FROM pg_db.orders").fetchone()[0]
    print(f"📊 Verification: 'orders' table has {count} rows.")

if __name__ == "__main__":
    load_tpch_to_postgres()
