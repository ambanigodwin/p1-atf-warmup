"""db.py - database connection and table creation (PostgreSQL / Neon)."""
import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Reads .env into environment variables when running locally.
# On the hosting platform there is no .env file; the platform injects the
# variables itself, and load_dotenv() simply does nothing.
load_dotenv()

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lists (
    id      SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id      SERIAL PRIMARY KEY,
    list_id INTEGER NOT NULL REFERENCES lists(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    is_done BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_lists_user_id ON lists(user_id);
CREATE INDEX IF NOT EXISTS idx_items_list_id ON items(list_id);
"""


@contextmanager
def get_db():
    """Open a connection, hand it out, then commit/rollback and close.

    Usage (note: PostgreSQL placeholders are %s, never f-strings):
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()      # a dict, e.g. user["email"]
    """
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to .env (local) "
                           "or the platform's environment variables (deployed).")
    conn = psycopg2.connect(url, cursor_factory=RealDictCursor, connect_timeout=10)
    try:
        yield conn
        conn.commit()      # everything succeeded -> save
    except Exception:
        conn.rollback()    # something failed -> undo partial changes
        raise
    finally:
        conn.close()       # always release the connection


def init_db():
    """Create the tables if they don't exist yet (safe to run repeatedly)."""
    with get_db() as conn:
        conn.cursor().execute(SCHEMA_SQL)


if __name__ == "__main__":
    init_db()
    print("Tables ready: users, lists, items")
