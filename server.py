from flask import Flask, jsonify, request
from flask_cors import CORS
import random
import string
import os

app = Flask(__name__)
CORS(app)

# Store active keys
keys = []

# Health check (for Render and quick status check)
@app.route("/")
def home():
    return jsonify({"status": "ok", "message": "Server is running"}), 200

# List all keys
@app.route("/list_keys", methods=["GET"])
def list_keys():
    return jsonify(keys), 200

# Generate a new key
@app.route("/generate_key", methods=["POST"])
def generate_key():
    new_key = ''.join(random.choices(string.ascii_uppercase + string.digits, k=16))
    keys.append(new_key)
    return jsonify({"key": new_key}), 201

# Validate a key (login check)
@app.route("/validate_key", methods=["POST"])
def validate_key():
    data = request.get_json()
    key = data.get("key")
    if key in keys:
        return jsonify({"valid": True}), 200
    return jsonify({"valid": False}), 401

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # Render provides PORT env
    app.run(host="0.0.0.0", port=port)
