from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "chat.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")


# --- Database helpers ---

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        conn.commit()


init_db()


# --- Auth helpers ---

def current_user() -> dict[str, Any] | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


# --- Routes ---

@app.route("/")
def index():
    user = current_user()
    if user:
        return render_template("chat.html", username=user["username"])
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""

    if len(username) < 3:
        return render_template("register.html", error="Username kamida 3 ta belgidan iborat bo'lsin.")
    if len(password) < 6:
        return render_template("register.html", error="Parol kamida 6 ta belgidan iborat bo'lsin.")

    password_hash = generate_password_hash(password)
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, password_hash, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return render_template("register.html", error="Bunday username band. Boshqasini tanlang.")

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""

    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if not row or not check_password_hash(row["password_hash"], password):
        return render_template("login.html", error="Login yoki parol noto'g'ri.")

    session["user_id"] = row["id"]
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --- API ---

@app.route("/api/messages", methods=["GET"])
def get_messages():
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    after_id_raw = request.args.get("after_id", "0")
    try:
        after_id = int(after_id_raw)
    except ValueError:
        after_id = 0

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.content, m.created_at, u.username
            FROM messages m
            JOIN users u ON u.id = m.user_id
            WHERE m.id > ?
            ORDER BY m.id ASC
            LIMIT 200
            """,
            (after_id,),
        ).fetchall()

    messages = [
        {
            "id": row["id"],
            "content": row["content"],
            "created_at": row["created_at"],
            "username": row["username"],
        }
        for row in rows
    ]

    return jsonify({"messages": messages})


@app.route("/api/messages", methods=["POST"])
def post_message():
    user = current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Xabar bo'sh bo'lmasin."}), 400
    if len(content) > 1000:
        return jsonify({"error": "Xabar juda uzun (1000 belgidan oshmasin)."}), 400

    created_at = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO messages (user_id, content, created_at) VALUES (?, ?, ?)",
            (user["id"], content, created_at),
        )
        conn.commit()
        message_id = cursor.lastrowid

    return jsonify({"id": message_id, "created_at": created_at})


if __name__ == "__main__":
    app.run(debug=True)
