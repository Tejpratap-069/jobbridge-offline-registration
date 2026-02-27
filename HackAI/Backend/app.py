from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import datetime

app = Flask(__name__)
CORS(app)

DATABASE = "jobbridge.db"


# ---------------------------
# Initialize Database
# ---------------------------
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS jobseekers (
            id TEXT PRIMARY KEY,
            name TEXT,
            phone TEXT UNIQUE,
            city TEXT,
            skills TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ---------------------------
# Health Check
# ---------------------------
@app.route("/api/health")
def health():
    return jsonify({"ok": True})


# ---------------------------
# Sync Endpoint
# ---------------------------
@app.route("/api/sync", methods=["POST"])
def sync():
    payload = request.get_json(silent=True)

    if payload is None:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    # Accept both formats:
    # { records: [...] }
    # OR [...]
    if isinstance(payload, dict):
        records = payload.get("records", [])
    elif isinstance(payload, list):
        records = payload
    else:
        return jsonify({"ok": False, "error": "Invalid payload format"}), 400

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    inserted = 0
    duplicates = 0
    errors = 0

    for record in records:
        try:
            # Safe field extraction
            rid = str(record.get("id") or "").strip()
            name = str(record.get("name") or "").strip()
            phone = str(record.get("phone") or "").strip()
            city = str(record.get("city") or "").strip()

            # Convert skills list → string
            skills_val = record.get("skills", "")
            if isinstance(skills_val, list):
                skills = ", ".join([str(s) for s in skills_val])
            else:
                skills = str(skills_val)

            # Auto-generate ID if missing
            if not rid:
                rid = "JBN" + datetime.now().strftime("%H%M%S%f")

            # Basic validation
            if not name or not phone:
                errors += 1
                continue

            c.execute("""
                INSERT INTO jobseekers
                (id, name, phone, city, skills, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                rid,
                name,
                phone,
                city,
                skills,
                "synced",
                datetime.now().isoformat()
            ))

            inserted += 1

        except sqlite3.IntegrityError:
            duplicates += 1
        except Exception:
            errors += 1

    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "inserted": inserted,
        "duplicates": duplicates,
        "errors": errors
    })


# ---------------------------
# Run Server
# ---------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)