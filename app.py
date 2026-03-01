from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import duckdb, boto3, os
from sqlalchemy import create_engine, text
from langchain_ollama import OllamaLLM
import sqlglot
from sqlglot import exp

app = FastAPI()

# K8s Environment Variables
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio.default.svc.cluster.local:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "0XMPGK7DRM8DJTUXKC13")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "nEkpt4xo5d+6zLQu+5lWTASmBm3cO9qFmgsQrpwj")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "secureagent-metadata")

# Download DuckDB from MinIO on startup
@app.on_event("startup")
def load_metadata_from_minio():
    print("📥 Downloading metadata catalog from MinIO...")
    s3 = boto3.client('s3', endpoint_url=MINIO_ENDPOINT,
                      aws_access_key_id=MINIO_ACCESS_KEY, aws_secret_access_key=MINIO_SECRET_KEY)
    s3.download_file(MINIO_BUCKET, 'metadata_catalog.db', 'metadata_catalog.db')
    print("✅ Metadata loaded.")

# Connect to native Mac Ollama via host.docker.internal
llm = OllamaLLM(model="llama3.2:3b", base_url="http://host.docker.internal:11434")

# Connect to K8s Postgres Service
pg_engine = create_engine("postgresql://postgres:password123@postgres-service:5432/tpch")

class QueryRequest(BaseModel):
    user_query: str

def get_allowed_context(user_id: str):
    con = duckdb.connect('metadata_catalog.db')
    res = con.execute("SELECT allowed_tables FROM user_permissions WHERE user_id = ?", [user_id]).fetchone()
    if not res: return None
    allowed = res[0]
    ddls = con.execute("SELECT ddl FROM schema_store WHERE table_name = ANY(?)", [allowed]).fetchall()
    con.close()
    return {"tables": allowed, "schema": "\n".join([d[0] for d in ddls])}

@app.get("/policy")
async def get_policy(x_user_id: str = Header(None), table: str = None):
    if not x_user_id:
        raise HTTPException(status_code=400, detail="x-user-id header is required")
    con = duckdb.connect('metadata_catalog.db')
    res = con.execute("SELECT allowed_tables FROM user_permissions WHERE user_id = ?", [x_user_id]).fetchone()
    con.close()
    if not res:
        raise HTTPException(status_code=404, detail=f"No policy found for user: {x_user_id}")
    allowed_tables = res[0]
    if table:
        allowed = table.lower() in [t.lower() for t in allowed_tables]
        return {"user": x_user_id, "table": table, "access": "allowed" if allowed else "denied"}
    return {"user": x_user_id, "allowed_tables": allowed_tables}

@app.post("/query")
async def ask_agent(request: QueryRequest, x_user_id: str = Header(None)):
    ctx = get_allowed_context(x_user_id)
    if not ctx: raise HTTPException(status_code=403, detail="Unauthorized")

    prompt = f"You are a SQL expert. Return ONLY the SQL query.\nAllowed Schema:\n{ctx['schema']}\nQuestion: {request.user_query}\nSQL:"
    generated_sql = llm.invoke(prompt).replace("```sql", "").replace("```", "").strip()

    try:
        parsed = sqlglot.parse_one(generated_sql)
        for table in parsed.find_all(exp.Table):
            if table.name.lower() not in [t.lower() for t in ctx['tables']]:
                raise HTTPException(status_code=403, detail=f"Access Denied to table: {table.name}")
    except Exception as e:
        return {"error": "Validation Failed", "details": str(e)}

    try:
        with pg_engine.connect() as conn:
            result = conn.execute(text(generated_sql))
            return {"user": x_user_id, "sql": generated_sql, "data": [dict(row) for row in result.mappings()]}
    except Exception as e:
        return {"error": "Execution Failed", "details": str(e)}
