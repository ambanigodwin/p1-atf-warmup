"""db.py - database connection and table creation (PostgreSQL / Neon)."""
import os

import psycopg2
from flask import g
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


def connect():
    """Open a brand-new connection to the database (low-level helper)."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to .env (local) "
                           "or the platform's environment variables (deployed).")
    return psycopg2.connect(url, cursor_factory=RealDictCursor, connect_timeout=10)


def get_db():
    """Return ONE connection per request (created on first use, then reused).

    Flask's `g` is a scratchpad that lives for a single request, so every
    function in the same request shares the same connection.

    Usage (placeholders are %s, never f-strings):
        conn = get_db()
        with conn:                      # commits on success, rolls back on error
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cur.fetchone()   # a dict, e.g. user["email"]
    """
    if "db_conn" not in g:
        g.db_conn = connect()
    return g.db_conn


def close_db(exception=None):
    """Close the request's connection. Registered with app.teardown_appcontext."""
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def init_db():
    """Create the tables if they don't exist yet (safe to run repeatedly).

    Uses its own connection (not get_db) because it also runs outside a request.
    """
    conn = connect()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_SQL)
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Tables ready: users, lists, items")