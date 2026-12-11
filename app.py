import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "instance", "taskflow.db"))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-in-production")

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                due_date TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            now = datetime.now().isoformat(timespec="minutes")
            samples = [
                ("Review deployment pipeline", "Check CodeBuild logs and CodeDeploy lifecycle events.", "High", "In Progress", ""),
                ("Update project documentation", "Add setup instructions and architecture notes.", "Medium", "Pending", ""),
                ("Test application health endpoint", "Verify /health returns a healthy response.", "Low", "Completed", ""),
            ]
            conn.executemany(
                "INSERT INTO tasks (title, description, priority, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                [(t, d, p, s, due, now) for t, d, p, s, due in samples]
            )

@app.route("/")
def index():
    with get_db() as conn:
        tasks = conn.execute("SELECT * FROM tasks ORDER BY CASE status WHEN 'In Progress' THEN 1 WHEN 'Pending' THEN 2 ELSE 3 END, id DESC").fetchall()
        total = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        completed = conn.execute("SELECT COUNT(*) FROM tasks WHERE status='Completed'").fetchone()[0]
        in_progress = conn.execute("SELECT COUNT(*) FROM tasks WHERE status='In Progress'").fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending'").fetchone()[0]
    return render_template("index.html", tasks=tasks, total=total, completed=completed,
                           in_progress=in_progress, pending=pending)

@app.route("/tasks", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if not title:
        flash("Please enter a task title.", "error")
        return redirect(url_for("index"))
    description = request.form.get("description", "").strip()
    priority = request.form.get("priority", "Medium")
    if priority not in ("Low", "Medium", "High"):
        priority = "Medium"
    due_date = request.form.get("due_date", "")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO tasks (title, description, priority, status, due_date, created_at) VALUES (?, ?, ?, 'Pending', ?, ?)",
            (title, description, priority, due_date, datetime.now().isoformat(timespec="minutes"))
        )
    flash("Task created successfully.", "success")
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>/status", methods=["POST"])
def update_status(task_id):
    status = request.form.get("status", "Pending")
    if status not in ("Pending", "In Progress", "Completed"):
        status = "Pending"
    with get_db() as conn:
        conn.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))
    flash("Task status updated.", "success")
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    with get_db() as conn:
        conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    flash("Task deleted.", "success")
    return redirect(url_for("index"))

@app.route("/health")
def health():
    try:
        with get_db() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="healthy", application="TaskFlow", database="connected"), 200
    except Exception:
        app.logger.exception("Health check failed")
        return jsonify(status="unhealthy"), 500

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
