from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3, os, time, secrets
from datetime import datetime, timedelta

DB = "licenses.db"
app = Flask(__name__)
CORS(app)

def init_db():
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            key TEXT NOT NULL UNIQUE,
            expiry INTEGER NOT NULL
        )
        """)
        conn.commit()

def row_to_dict(row):
    return {"id": row[0], "username": row[1], "key": row[2], "expiry": row[3]}

def gen_key():
    # xxxx-xxxx-xxxx
    return "-".join(secrets.token_hex(2) for _ in range(3))

@app.route("/verify_key", methods=["POST"])
def verify_key():
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username", "").strip()
    key = data.get("key", "").strip()
    if not username or not key:
        return jsonify({"valid": False, "reason": "missing"}), 400
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, key, expiry FROM keys WHERE username=? AND key=?", (username, key))
        row = c.fetchone()
        if not row:
            return jsonify({"valid": False}), 200
        if int(row[3]) < int(time.time()):
            return jsonify({"valid": False}), 200
        return jsonify({"valid": True}), 200

@app.route("/generate_key", methods=["POST"])
def generate_key():
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username", "").strip()
    days = int(data.get("days", 0))
    hours = int(data.get("hours", 0))
    if not username or (days <= 0 and hours <= 0):
        return jsonify({"error": "username and duration required"}), 400
    delta = timedelta(days=days, hours=hours)
    expiry = int((datetime.utcnow() + delta).timestamp())
    key = gen_key()
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO keys (username, key, expiry) VALUES (?, ?, ?)", (username, key, expiry))
        conn.commit()
    return jsonify({"username": username, "key": key, "expiry": expiry}), 200

@app.route("/revoke_keys", methods=["POST"])
def revoke_keys():
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username", "").strip()
    if not username:
        return jsonify({"error": "username required"}), 400
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM keys WHERE username=?", (username,))
        conn.commit()
    return jsonify({"ok": True}), 200

@app.route("/list_keys", methods=["GET"])
def list_keys():
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, key, expiry FROM keys ORDER BY expiry DESC")
        rows = c.fetchall()
    return jsonify([row_to_dict(r) for r in rows]), 200

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
