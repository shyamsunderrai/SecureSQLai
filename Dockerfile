FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by psycopg2 and duckdb
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir \
    duckdb \
    sqlalchemy \
    psycopg2-binary \
    fastapi \
    uvicorn \
    langchain \
    langchain-community \
    langchain-ollama \
    boto3 \
    sqlglot

COPY app.py .

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
