from datetime import datetime
from flask import Blueprint, g, jsonify, render_template, request

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES

compass_bp = Blueprint("life_compass", __name__)


@compass_bp.route("/module/life-compass", methods=["GET"])
@login_required
def life_compass_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/life_compass.html",
        active_page="life-compass",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@compass_bp.route("/api/compass/overview", methods=["GET"])
@login_required
def compass_overview():
    db = get_db()
    goals = [
        dict(r)
        for r in db.execute(
            "SELECT id, title, category, progress, due_date, priority, status FROM goals WHERE user_id = ? ORDER BY id DESC",
            (g.user["id"],),
        ).fetchall()
    ]
    tasks = [
        dict(r)
        for r in db.execute(
            "SELECT id, title, duration_mins, due_label, is_done FROM tasks WHERE user_id = ? ORDER BY is_done ASC, id DESC",
            (g.user["id"],),
        ).fetchall()
    ]

    overall_progress = round(sum(x["progress"] for x in goals) / len(goals)) if goals else 0
    current_focus = goals[0]["title"] if goals else "No active goal yet"
    pending_tasks = [t for t in tasks if not t["is_done"]]
    today_priority = pending_tasks[0]["title"] if pending_tasks else "All tasks complete!"

    return jsonify(
        {
            "stats": {
                "goals_count": len(goals),
                "current_focus": current_focus,
                "overall_progress": overall_progress,
                "today_priority": today_priority,
                "done_tasks": len(tasks) - len(pending_tasks),
                "total_tasks": len(tasks),
            },
            "goals": goals,
            "tasks": tasks,
        }
    ), 200


@compass_bp.route("/api/compass/goals", methods=["POST"])
@login_required
def add_goal():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Goal title is required."}), 400
    category = (data.get("category") or "Personal").strip()
    progress = max(0, min(100, int(data.get("progress") or 0)))
    due_date = (data.get("due_date") or "Ongoing").strip()
    priority = (data.get("priority") or "Medium").strip()

    db = get_db()
    cur = db.execute(
        "INSERT INTO goals (user_id, title, category, progress, due_date, priority) VALUES (?, ?, ?, ?, ?, ?)",
        (g.user["id"], title, category, progress, due_date, priority),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'life-compass', 'goal_added', ?)",
        (g.user["id"], f"Added goal: {title}"),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201


@compass_bp.route("/api/compass/goals/<int:goal_id>", methods=["PATCH", "DELETE"])
@login_required
def update_or_delete_goal(goal_id: int):
    db = get_db()
    if request.method == "DELETE":
        db.execute("DELETE FROM goals WHERE id = ? AND user_id = ?", (goal_id, g.user["id"]))
        db.commit()
        return jsonify({"status": "deleted"}), 200

    data = request.get_json(silent=True) or {}
    progress = max(0, min(100, int(data.get("progress") or 0)))
    db.execute("UPDATE goals SET progress = ? WHERE id = ? AND user_id = ?", (progress, goal_id, g.user["id"]))
    db.commit()
    return jsonify({"status": "updated", "progress": progress}), 200


@compass_bp.route("/api/compass/tasks", methods=["POST"])
@login_required
def add_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Task title is required."}), 400
    duration_mins = max(5, int(data.get("duration_mins") or 30))
    due_label = (data.get("due_label") or "Today").strip()

    db = get_db()
    cur = db.execute(
        "INSERT INTO tasks (user_id, title, duration_mins, due_label) VALUES (?, ?, ?, ?)",
        (g.user["id"], title, duration_mins, due_label),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'life-compass', 'task_added', ?)",
        (g.user["id"], f"Added task: {title}"),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201


@compass_bp.route("/api/compass/tasks/<int:task_id>", methods=["PATCH", "DELETE"])
@login_required
def toggle_or_delete_task(task_id: int):
    db = get_db()
    if request.method == "DELETE":
        db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, g.user["id"]))
        db.commit()
        return jsonify({"status": "deleted"}), 200

    data = request.get_json(silent=True) or {}
    is_done = 1 if data.get("is_done") else 0
    db.execute("UPDATE tasks SET is_done = ? WHERE id = ? AND user_id = ?", (is_done, task_id, g.user["id"]))
    db.commit()
    return jsonify({"status": "updated", "is_done": is_done}), 200
