import duckdb

def init_catalog():
    # This creates/connects to your local metadata file
    con = duckdb.connect('metadata_catalog.db')
    
    # 1. CLEAN SLATE: Drop tables if they exist to avoid conflict errors
    con.execute("DROP TABLE IF EXISTS schema_store")
    con.execute("DROP TABLE IF EXISTS user_permissions")
    
    # 2. CREATE TABLES with Primary Keys
    con.execute("CREATE TABLE schema_store (table_name TEXT PRIMARY KEY, ddl TEXT)")
    con.execute("CREATE TABLE user_permissions (user_id TEXT PRIMARY KEY, allowed_tables TEXT[])")
    
    # 3. INSERT DATA
    # We load the standard TPC-H schema definitions here so the LLM understands them
    tables = [
        ('orders', 'CREATE TABLE orders (o_orderkey INT, o_custkey INT, o_orderstatus CHAR(1), o_totalprice DECIMAL, o_orderdate DATE, o_orderpriority CHAR(15), o_clerk CHAR(15), o_shippriority INT, o_comment VARCHAR)'),
        ('lineitem', 'CREATE TABLE lineitem (l_orderkey INT, l_partkey INT, l_suppkey INT, l_linenumber INT, l_quantity DECIMAL, l_extendedprice DECIMAL, l_discount DECIMAL, l_tax DECIMAL, l_returnflag CHAR(1), l_linestatus CHAR(1), l_shipdate DATE, l_commitdate DATE, l_receiptdate DATE, l_shipinstruct CHAR(25), l_shipmode CHAR(10), l_comment VARCHAR)')
    ]
    
    print("Store Schema...")
    for name, ddl in tables:
        con.execute("INSERT INTO schema_store VALUES (?, ?)", [name, ddl])
    
    print("Store Permissions...")
    # Define your 2 users
    con.execute("INSERT INTO user_permissions VALUES ('analyst_joe', ['orders'])")
    con.execute("INSERT INTO user_permissions VALUES ('admin_bob', ['orders', 'lineitem'])")
    
    con.close()
    print("✅ Metadata Catalog (metadata_catalog.db) created successfully!")

if __name__ == "__main__":
    init_catalog()
