"""Lists and items routes (Person 3).

Needs from teammates:
  db.get_db()  -> one psycopg2 connection per request (Person 1)
  Flask-Login set up, with current_user.id = users.id (Persons 1 and 2)
"""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required
from psycopg2.extras import RealDictCursor

from db import get_db

bp = Blueprint("lists", __name__)


def query(sql, params, fetch=False):
    """Run SQL in a transaction; return rows as dicts if fetch is True."""
    conn = get_db()
    with conn:  # commits on success, rolls back on error
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None


def check_list(list_id):
    """404 unless the list belongs to the logged-in user."""
    if not query("SELECT id FROM lists WHERE id = %s AND user_id = %s",
                 (list_id, current_user.id), fetch=True):
        abort(404)


def check_item(item_id):
    """404 unless the item's list belongs to the logged-in user."""
    if not query(
        "SELECT items.id FROM items JOIN lists ON lists.id = items.list_id "
        "WHERE items.id = %s AND lists.user_id = %s",
        (item_id, current_user.id), fetch=True,
    ):
        abort(404)


def form_value(field, label):
    value = request.form.get(field, "").strip()
    if not value:
        flash(f"{label} cannot be empty.", "error")
    return value


def back():
    return redirect(url_for("lists.dashboard"))


@bp.get("/dashboard")
@login_required
def dashboard():
    lists = query("SELECT id, title FROM lists WHERE user_id = %s ORDER BY id",
                  (current_user.id,), fetch=True)
    for entry in lists:
        entry["items"] = query(
            "SELECT id, content, is_done FROM items WHERE list_id = %s "
            "ORDER BY is_done, id", (entry["id"],), fetch=True)
        entry["open_count"] = sum(not i["is_done"] for i in entry["items"])
    return render_template("dashboard.html", lists=lists)


@bp.post("/lists/create")
@login_required
def create_list():
    title = form_value("title", "List title")
    if title:
        query("INSERT INTO lists (user_id, title) VALUES (%s, %s)",
              (current_user.id, title))
    return back()


@bp.post("/lists/<int:list_id>/rename")
@login_required
def rename_list(list_id):
    check_list(list_id)
    title = form_value("title", "List title")
    if title:
        query("UPDATE lists SET title = %s WHERE id = %s", (title, list_id))
    return back()


@bp.post("/lists/<int:list_id>/delete")
@login_required
def delete_list(list_id):
    check_list(list_id)
    query("DELETE FROM items WHERE list_id = %s; "
          "DELETE FROM lists WHERE id = %s", (list_id, list_id))
    return back()


@bp.post("/lists/<int:list_id>/items/add")
@login_required
def add_item(list_id):
    check_list(list_id)
    content = form_value("content", "Item")
    if content:
        query("INSERT INTO items (list_id, content, is_done) "
              "VALUES (%s, %s, FALSE)", (list_id, content))
    return back()


@bp.post("/items/<int:item_id>/edit")
@login_required
def edit_item(item_id):
    check_item(item_id)
    content = form_value("content", "Item")
    if content:
        query("UPDATE items SET content = %s WHERE id = %s",
              (content, item_id))
    return back()


@bp.post("/items/<int:item_id>/toggle")
@login_required
def toggle_item(item_id):
    check_item(item_id)
    query("UPDATE items SET is_done = NOT is_done WHERE id = %s", (item_id,))
    return back()


@bp.post("/items/<int:item_id>/delete")
@login_required
def delete_item(item_id):
    check_item(item_id)
    query("DELETE FROM items WHERE id = %s", (item_id,))
    return back()
