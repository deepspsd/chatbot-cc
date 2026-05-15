"""
DB Setup - Creates PostgreSQL tables in Aiven.
Run this once before starting the app.

Usage:
    python db_setup.py
"""
import os
import sys

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def setup():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is missing. Add your Aiven Service URI to .env.")

    conn = psycopg2.connect(database_url)
    conn.autocommit = True
    cur = conn.cursor()

    print("Creating Aiven PostgreSQL tables...")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id          TEXT PRIMARY KEY,
            title       TEXT NOT NULL DEFAULT 'New Chat',
            created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id               SERIAL PRIMARY KEY,
            conversation_id  TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role             TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content          TEXT NOT NULL,
            created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_messages_conv_id
        ON messages (conversation_id, created_at ASC);
    """)

    cur.close()
    conn.close()
    print("Tables created successfully.")
    print("   - conversations")
    print("   - messages")
    print("\nYou can now run: python app.py")


if __name__ == "__main__":
    try:
        setup()
    except psycopg2.OperationalError as exc:
        print("Aiven connection failed.", file=sys.stderr)
        print(str(exc).strip(), file=sys.stderr)
        print(
            "\nCheck that DATABASE_URL in .env is the exact Aiven Service URI, "
            "including the latest password and sslmode=require.",
            file=sys.stderr,
        )
        raise SystemExit(1)
