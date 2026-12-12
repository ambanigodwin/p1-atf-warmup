"""app.py - app initialization, session security, and Blueprint registration."""
import os

from dotenv import load_dotenv
load_dotenv()  # must run before we read any os.environ values below

from flask import Flask, jsonify
from flask_login import LoginManager, UserMixin
from werkzeug.middleware.proxy_fix import ProxyFix

from db import close_db, get_db, init_db

app = Flask(__name__)

# ---------- Secret key (from environment, never hard-coded) ----------
secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    # Fail loudly at startup instead of running with an insecure app.
    raise RuntimeError("SECRET_KEY is not set. Add it to .env or the host's env vars.")
app.config["SECRET_KEY"] = secret_key

# ---------- Session / cookie security ----------
IS_PROD = os.environ.get("APP_ENV", "development") == "production"
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,      # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE="Lax",     # basic CSRF protection
    SESSION_COOKIE_SECURE=IS_PROD,     # only sent over HTTPS (off locally: http)
    REMEMBER_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SAMESITE="Lax",
    REMEMBER_COOKIE_SECURE=IS_PROD,
)

# The host terminates HTTPS and forwards plain HTTP to us. ProxyFix makes Flask
# trust the X-Forwarded-* headers so it knows the original request was HTTPS.
if IS_PROD:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# ---------- Flask-Login ----------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "auth.login"   # where to send logged-out users


class User(UserMixin):
    def __init__(self, id, email):
        self.id = id
        self.email = email


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login calls this on each request to turn the session's user id into a User."""
    conn = get_db()
    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users WHERE id = %s", (int(user_id),))
            row = cur.fetchone()
    return User(row["id"], row["email"]) if row else None


# ---------- Database ----------
app.teardown_appcontext(close_db)   # close the request's connection when it ends
init_db()                           # create tables if they don't exist

# ---------- Blueprints (teammates add theirs here) ----------
from lists import bp as lists_bp      # lists.py names its Blueprint "bp"
app.register_blueprint(lists_bp)

# from auth import auth_bp            # uncomment when the auth module lands
# app.register_blueprint(auth_bp)


@app.route("/health")
def health():
    """Quick check that the app AND the database are reachable."""
    conn = get_db()
    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(debug=not IS_PROD)