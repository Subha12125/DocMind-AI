"""Infrastructure initialization script for DocMind-AI.

Initializes PostgreSQL schema and sets up the Pinecone serverless vector index.
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# Load environment configuration
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_HOST", "docmind-enterprice-ai-index")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")
EMBED_DIM = int(os.getenv("EMBED_DIM", "1024"))


def init_postgres() -> bool:
    """Apply infra/schema.sql to PostgreSQL database."""
    print("\n--- [1/2] Initializing PostgreSQL Schema ---")
    if not DATABASE_URL:
        print("[ERROR] DATABASE_URL is not set in .env")
        return False

    schema_file = Path(__file__).resolve().parent.parent / "infra" / "schema.sql"
    if not schema_file.exists():
        print(f"[ERROR] Schema file not found: {schema_file}")
        return False

    with open(schema_file, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    try:
        import psycopg

        print(f"Connecting to PostgreSQL database...")
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(schema_sql)
            conn.commit()

            # Verify tables
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    ORDER BY table_name;
                """)
                tables = [row[0] for row in cur.fetchall()]

        print(f"[SUCCESS] PostgreSQL schema applied successfully!")
        print(f"Existing public tables ({len(tables)}): {', '.join(tables)}")
        return True

    except Exception as exc:
        print(f"[ERROR] Failed to initialize PostgreSQL: {exc}")
        return False


def init_pinecone() -> bool:
    """Create and verify Pinecone serverless vector index."""
    print("\n--- [2/2] Initializing Pinecone Vector Index ---")
    if not PINECONE_API_KEY:
        print("[ERROR] PINECONE_API_KEY is not set in .env")
        return False

    try:
        from pinecone import Pinecone, ServerlessSpec

        print("Connecting to Pinecone...")
        pc = Pinecone(api_key=PINECONE_API_KEY)

        # List existing indexes
        existing_indexes = [idx.name for idx in pc.list_indexes()]
        print(f"Existing Pinecone indexes: {existing_indexes}")

        # Clean index name if full URL was provided
        index_name = PINECONE_INDEX_NAME.strip().lower()
        if ".pinecone.io" in index_name:
            index_name = index_name.split(".")[0]

        if index_name not in existing_indexes:
            print(f"Creating serverless index '{index_name}' (dimension={EMBED_DIM}, metric=cosine, cloud={PINECONE_CLOUD}, region={PINECONE_REGION})...")
            pc.create_index(
                name=index_name,
                dimension=EMBED_DIM,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=PINECONE_CLOUD,
                    region=PINECONE_REGION,
                ),
            )
            print(f"Waiting for index '{index_name}' to become ready...")
            timeout = 60
            start_time = time.time()
            while time.time() - start_time < timeout:
                status = pc.describe_index(index_name).status
                if status.get("ready"):
                    print(f"[SUCCESS] Index '{index_name}' is ready!")
                    break
                time.sleep(3)
        else:
            print(f"[SUCCESS] Index '{index_name}' already exists.")

        index_info = pc.describe_index(index_name)
        print(f"Index Host: {index_info.host}")
        print(f"Index Status: ready={index_info.status.get('ready', False)}")
        return True

    except Exception as exc:
        print(f"[ERROR] Failed to initialize Pinecone index: {exc}")
        return False


def main():
    print("==================================================")
    print("      DocMind-AI Infrastructure Initialization     ")
    print("==================================================")

    pg_ok = init_postgres()
    pc_ok = init_pinecone()

    print("\n==================================================")
    if pg_ok and pc_ok:
        print(" [SUCCESS] All Data Infrastructure Initialized! ")
    else:
        print(" [PARTIAL/FAILED] One or more components failed. ")
    print("==================================================")


if __name__ == "__main__":
    main()
