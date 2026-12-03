from datetime import datetime
from flask import Blueprint, g, jsonify, render_template, request

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES

focus_bp = Blueprint("focus_bloom", __name__)


@focus_bp.route("/module/focus-bloom", methods=["GET"])
@login_required
def focus_bloom_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/focus_bloom.html",
        active_page="focus-bloom",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@focus_bp.route("/api/focus/summary", methods=["GET"])
@login_required
def focus_summary():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, task_title, mode, target_mins, focused_seconds, interruptions, quality_score, growth_stage, created_at
        FROM focus_sessions
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 20
        """,
        (g.user["id"],),
    ).fetchall()
    sessions = [dict(r) for r in rows]

    total_mins = sum(s["focused_seconds"] for s in sessions) // 60
    total_sessions = len(sessions)
    avg_quality = round(sum(s["quality_score"] for s in sessions) / total_sessions) if total_sessions else 0
    total_growth = sum(1 for s in sessions if s["growth_stage"] in ("Sapling", "Bloom"))

    tasks = db.execute(
        "SELECT id, title, duration_mins, is_done FROM tasks WHERE user_id = ? ORDER BY is_done ASC, id DESC LIMIT 10",
        (g.user["id"],),
    ).fetchall()

    return jsonify(
        {
            "insights": {
                "total_focused_mins": total_mins,
                "total_sessions": total_sessions,
                "avg_quality": avg_quality,
                "total_growth": total_growth,
            },
            "sessions": sessions,
            "tasks": [dict(t) for t in tasks],
        }
    ), 200


@focus_bp.route("/api/focus/sessions", methods=["POST"])
@login_required
def save_focus_session():
    data = request.get_json(silent=True) or {}
    task_title = (data.get("task_title") or "Focused Study Session").strip()
    mode = (data.get("mode") or "Focus Timer").strip()
    target_mins = max(1, int(data.get("target_mins") or 30))
    focused_seconds = max(0, int(data.get("focused_seconds") or 0))
    interruptions = max(0, int(data.get("interruptions") or 0))

    pct = min(100, round((focused_seconds / (target_mins * 60)) * 100)) if target_mins else 0
    quality = max(20, min(100, pct - interruptions * 10))
    if pct >= 90:
        stage = "Bloom"
    elif pct >= 55:
        stage = "Sapling"
    elif pct >= 20:
        stage = "Sprout"
    else:
        stage = "Seed"

    db = get_db()
    db.execute(
        """
        INSERT INTO focus_sessions (user_id, task_title, mode, target_mins, focused_seconds, interruptions, quality_score, growth_stage)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (g.user["id"], task_title, mode, target_mins, focused_seconds, interruptions, quality, stage),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'focus-bloom', 'session', ?)",
        (g.user["id"], f"Focused {focused_seconds // 60}m on {task_title} ({stage})"),
    )
    db.commit()

    return jsonify(
        {
            "status": "saved",
            "summary": {
                "task": task_title,
                "selected_duration": f"{target_mins} min",
                "actual_focused": f"{focused_seconds // 60}m {focused_seconds % 60}s",
                "interruptions": interruptions,
                "focus_quality": f"{quality}%",
                "growth_stage": stage,
                "progress_pct": pct,
                "recommended_next": f"Continue another {target_mins} minutes" if pct >= 80 else "Try a short Mood Quest reset, then resume for 20 min",
            },
        }
    ), 201
