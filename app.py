
from flask import Flask, render_template, request, jsonify, Response
import sqlite3
import csv
import io
import json
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
DB_PATH = Path(__file__).with_name("voxmemory.db")


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            category TEXT NOT NULL DEFAULT 'Personal'
        )
    """)

    columns = [
        row["name"] for row in
        conn.execute("PRAGMA table_info(memories)").fetchall()
    ]

    if "category" not in columns:
        conn.execute("""
            ALTER TABLE memories
            ADD COLUMN category TEXT NOT NULL DEFAULT 'Personal'
        """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            remind_at TEXT NOT NULL,
            is_done INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/memories", methods=["POST"])
def save_memory():
    data = request.get_json() or {}
    content = data.get("content", "").strip()
    category = data.get("category", "Personal").strip()

    allowed = ["Personal", "Work", "Education",
               "Meetings", "Important Notes"]

    if not content:
        return jsonify({"error": "Memory cannot be empty"}), 400

    if category not in allowed:
        return jsonify({"error": "Invalid category"}), 400

    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO memories (content, created_at, category)
            VALUES (?, ?, ?)
        """, (content, datetime.now().isoformat(sep=" ", timespec="seconds"),
              category))
        conn.commit()
    finally:
        conn.close()

    return jsonify({"message": "Memory saved successfully"})


@app.route("/api/memories", methods=["GET"])
def get_memories():
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM memories ORDER BY id DESC"
        ).fetchall()
        return jsonify([dict(row) for row in rows])
    finally:
        conn.close()


@app.route("/api/memories/<int:memory_id>", methods=["PUT"])
def edit_memory(memory_id):
    data = request.get_json() or {}
    content = data.get("content", "").strip()

    if not content:
        return jsonify({"error": "Memory cannot be empty"}), 400

    conn = get_db()
    try:
        if "category" in data:
            category = data.get("category", "").strip()
            allowed = ["Personal", "Work", "Education",
                       "Meetings", "Important Notes"]

            if category not in allowed:
                return jsonify({"error": "Invalid category"}), 400

            cursor = conn.execute(
                "UPDATE memories SET content=?, category=? WHERE id=?",
                (content, category, memory_id)
            )
        else:
            cursor = conn.execute(
                "UPDATE memories SET content=? WHERE id=?",
                (content, memory_id)
            )

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Memory not found"}), 404

        return jsonify({"message": "Memory updated"})
    finally:
        conn.close()


@app.route("/api/memories/<int:memory_id>", methods=["DELETE"])
def delete_memory(memory_id):
    conn = get_db()
    try:
        cursor = conn.execute(
            "DELETE FROM memories WHERE id=?", (memory_id,)
        )
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Memory not found"}), 404

        return jsonify({"message": "Memory deleted"})
    finally:
        conn.close()


@app.route("/api/export/memories", methods=["GET"])
def export_memories():
    conn = get_db()
    try:
        memories = conn.execute("""
            SELECT id, content, category, created_at
            FROM memories ORDER BY id ASC
        """).fetchall()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Memory", "Category", "Created At"])

        for memory in memories:
            writer.writerow([
                memory["id"], memory["content"],
                memory["category"], memory["created_at"]
            ])

        return Response(
            "\ufeff" + output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition":
                "attachment; filename=VoxMemory_Memories.csv"
            }
        )
    finally:
        conn.close()


# CREATE JSON BACKUP
@app.route("/api/backup", methods=["GET"])
def create_backup():
    conn = get_db()
    try:
        memories = [
            dict(row) for row in conn.execute(
                "SELECT * FROM memories ORDER BY id ASC"
            ).fetchall()
        ]

        reminders = [
            dict(row) for row in conn.execute(
                "SELECT * FROM reminders ORDER BY id ASC"
            ).fetchall()
        ]

        backup_data = {
            "app": "VoxMemory",
            "backup_date": datetime.now().isoformat(),
            "memories": memories,
            "reminders": reminders
        }

        return Response(
            json.dumps(backup_data, indent=4, ensure_ascii=False),
            mimetype="application/json",
            headers={
                "Content-Disposition":
                "attachment; filename=VoxMemory_Backup.json"
            }
        )
    finally:
        conn.close()


# RESTORE JSON BACKUP
@app.route("/api/restore", methods=["POST"])
def restore_backup():
    if "backup" not in request.files:
        return jsonify({"error": "Please select a backup file"}), 400

    file = request.files["backup"]

    if not file.filename.lower().endswith(".json"):
        return jsonify({"error": "Please upload a JSON backup file"}), 400

    try:
        data = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return jsonify({"error": "Invalid JSON backup file"}), 400

    if not isinstance(data, dict) or data.get("app") != "VoxMemory":
        return jsonify({"error": "This is not a VoxMemory backup"}), 400

    memories = data.get("memories")
    reminders = data.get("reminders")

    if not isinstance(memories, list) or not isinstance(reminders, list):
        return jsonify({"error": "Backup data is incomplete"}), 400

    allowed = ["Personal", "Work", "Education",
               "Meetings", "Important Notes"]

    for memory in memories:
        if not isinstance(memory, dict):
            return jsonify({"error": "Invalid memory data"}), 400
        if not isinstance(memory.get("content"), str) or not memory["content"].strip():
            return jsonify({"error": "Invalid memory content"}), 400
        if memory.get("category", "Personal") not in allowed:
            return jsonify({"error": "Invalid memory category"}), 400

    for reminder in reminders:
        if not isinstance(reminder, dict):
            return jsonify({"error": "Invalid reminder data"}), 400
        if not isinstance(reminder.get("content"), str) or not reminder["content"].strip():
            return jsonify({"error": "Invalid reminder content"}), 400
        if not isinstance(reminder.get("remind_at"), str):
            return jsonify({"error": "Invalid reminder date"}), 400

    conn = get_db()
    try:
        # Add backup records without deleting existing records.
        for memory in memories:
            conn.execute("""
                INSERT INTO memories (content, created_at, category)
                VALUES (?, ?, ?)
            """, (
                memory["content"],
                memory.get("created_at") or datetime.now().isoformat(sep=" "),
                memory.get("category", "Personal")
            ))

        for reminder in reminders:
            conn.execute("""
                INSERT INTO reminders
                (content, remind_at, is_done, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                reminder["content"],
                reminder["remind_at"],
                1 if reminder.get("is_done") else 0,
                reminder.get("created_at") or datetime.now().isoformat(sep=" ")
            ))

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return jsonify({
        "message": "Backup restored successfully",
        "memories_restored": len(memories),
        "reminders_restored": len(reminders)
    })


@app.route("/api/reminders", methods=["POST"])
def create_reminder():
    data = request.get_json() or {}
    content = data.get("content", "").strip()
    remind_at = data.get("remind_at", "").strip()

    if not content or not remind_at:
        return jsonify({"error": "Enter reminder and date/time"}), 400

    try:
        datetime.fromisoformat(remind_at)
    except ValueError:
        return jsonify({"error": "Invalid date or time"}), 400

    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO reminders (content, remind_at)
            VALUES (?, ?)
        """, (content, remind_at))
        conn.commit()
        return jsonify({"message": "Reminder created"})
    finally:
        conn.close()


@app.route("/api/reminders", methods=["GET"])
def get_reminders():
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM reminders ORDER BY remind_at ASC"
        ).fetchall()
        return jsonify([dict(row) for row in rows])
    finally:
        conn.close()


@app.route("/api/reminders/<int:reminder_id>", methods=["PUT"])
def complete_reminder(reminder_id):
    conn = get_db()
    try:
        cursor = conn.execute(
            "UPDATE reminders SET is_done=1 WHERE id=?",
            (reminder_id,)
        )
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Reminder not found"}), 404

        return jsonify({"message": "Reminder completed"})
    finally:
        conn.close()


@app.route("/api/reminders/<int:reminder_id>", methods=["DELETE"])
def delete_reminder(reminder_id):
    conn = get_db()
    try:
        cursor = conn.execute(
            "DELETE FROM reminders WHERE id=?", (reminder_id,)
        )
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Reminder not found"}), 404

        return jsonify({"message": "Reminder deleted"})
    finally:
        conn.close()


@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    conn = get_db()
    try:
        total_memories = conn.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0]

        total_reminders = conn.execute(
            "SELECT COUNT(*) FROM reminders"
        ).fetchone()[0]

        pending = conn.execute(
            "SELECT COUNT(*) FROM reminders WHERE is_done=0"
        ).fetchone()[0]

        completed = conn.execute(
            "SELECT COUNT(*) FROM reminders WHERE is_done=1"
        ).fetchone()[0]

        return jsonify({
            "total_memories": total_memories,
            "total_reminders": total_reminders,
            "pending_reminders": pending,
            "completed_reminders": completed
        })
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    app.run(debug=True, use_reloader=False)
