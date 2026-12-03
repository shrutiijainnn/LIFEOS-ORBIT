from datetime import datetime
from flask import Blueprint, g, jsonify, render_template, request

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.document_intelligence.processor import _call_gemini

you_bp = Blueprint("you_profile", __name__)


def _build_real_insights(uid: int, goals: list, skills: list, docs: list, focus_rows: list, mood_rows: list) -> list[dict]:
    insights = []

    if focus_rows:
        total_mins = sum(r["focused_seconds"] for r in focus_rows) // 60
        avg_q = round(sum(r["quality_score"] for r in focus_rows) / len(focus_rows))
        insights.append(
            {
                "tone": "indigo",
                "title": f"You completed {len(focus_rows)} focus session(s) ({total_mins} min total).",
                "detail": f"Average focus quality is {avg_q}%. Keep building steady momentum in Focus Bloom.",
            }
        )
    else:
        insights.append(
            {
                "tone": "indigo",
                "title": "No focus sessions recorded yet.",
                "detail": "Try a 25-minute Focus Bloom session to discover your peak productivity window.",
            }
        )

    if goals:
        avg_prog = round(sum(x["progress"] for x in goals) / len(goals))
        top_goal = goals[0]["title"]
        insights.append(
            {
                "tone": "sky",
                "title": f"Average progress across {len(goals)} goal(s) is {avg_prog}%.",
                "detail": f"Primary active goal: '{top_goal}'. Break pending steps into today's tasks.",
            }
        )
    else:
        insights.append(
            {
                "tone": "sky",
                "title": "Define your first personal or academic goal.",
                "detail": "Click + Add Goal to start tracking milestones across LIFEOS ORBIT.",
            }
        )

    if skills or docs:
        insights.append(
            {
                "tone": "amber",
                "title": f"Tracking {len(skills)} skill(s) and {len(docs)} uploaded document(s).",
                "detail": "Use Document Intelligence or LIA Space to turn your files into structured study plans.",
            }
        )
    else:
        insights.append(
            {
                "tone": "amber",
                "title": "Build your knowledge base.",
                "detail": "Add your skills or upload notes/resume in Document Intelligence for richer insights.",
            }
        )

    return insights


@you_bp.route("/module/you", methods=["GET"])
@login_required
def you_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/you.html",
        active_page="you",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@you_bp.route("/api/you/overview", methods=["GET"])
@login_required
def you_overview():
    db = get_db()
    uid = g.user["id"]

    profile = db.execute(
        "SELECT headline, bio, tags FROM user_profiles WHERE user_id = ?", (uid,)
    ).fetchone()
    if profile is None:
        db.execute("INSERT INTO user_profiles (user_id) VALUES (?)", (uid,))
        db.commit()
        profile_dict = {"headline": "Student | AI Enthusiast", "bio": "", "tags": "Student,Tech,Creative"}
    else:
        profile_dict = dict(profile)

    goals = [
        dict(r)
        for r in db.execute(
            "SELECT id, title, category, progress, due_date FROM goals WHERE user_id = ? ORDER BY id DESC LIMIT 15",
            (uid,),
        ).fetchall()
    ]
    skills = [
        dict(r)
        for r in db.execute(
            "SELECT id, name, proficiency FROM skills WHERE user_id = ? ORDER BY proficiency DESC, id DESC",
            (uid,),
        ).fetchall()
    ]
    docs = [
        dict(r)
        for r in db.execute(
            "SELECT id, filename, file_type, file_size, created_at FROM documents WHERE user_id = ? ORDER BY id DESC LIMIT 8",
            (uid,),
        ).fetchall()
    ]
    tasks = [
        dict(r)
        for r in db.execute(
            "SELECT id, title, due_label, is_done FROM tasks WHERE user_id = ? ORDER BY is_done ASC, id DESC LIMIT 8",
            (uid,),
        ).fetchall()
    ]
    activity = [
        dict(r)
        for r in db.execute(
            "SELECT module_slug, summary, created_at FROM activity_logs WHERE user_id = ? ORDER BY id DESC LIMIT 6",
            (uid,),
        ).fetchall()
    ]
    focus_rows = [
        dict(r)
        for r in db.execute(
            "SELECT focused_seconds, quality_score FROM focus_sessions WHERE user_id = ?",
            (uid,),
        ).fetchall()
    ]
    mood_rows = [
        dict(r)
        for r in db.execute(
            "SELECT mood FROM mood_logs WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (uid,),
        ).fetchall()
    ]
    ml_count = db.execute("SELECT COUNT(*) FROM prediction_runs WHERE user_id = ?", (uid,)).fetchone()[0]
    goals_avg = round(sum(x["progress"] for x in goals) / len(goals)) if goals else 0

    insights = _build_real_insights(uid, goals, skills, docs, focus_rows, mood_rows)

    return jsonify(
        {
            "user": g.user,
            "profile": profile_dict,
            "quick_info": {
                "active_goals": len(goals),
                "goals_progress_pct": goals_avg,
                "documents": len(docs),
                "skills": len(skills),
                "focus_sessions": len(focus_rows),
                "mood_checkins": len(mood_rows),
                "predictions_run": ml_count,
                "insights_ready": len(insights),
            },
            "goals": goals,
            "skills": skills,
            "documents": docs,
            "tasks": tasks,
            "activity": activity,
            "insights": insights,
        }
    ), 200


@you_bp.route("/api/you/profile", methods=["POST"])
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    headline = (data.get("headline") or "").strip()[:120]
    bio = (data.get("bio") or "").strip()[:600]
    tags = (data.get("tags") or "").strip()[:200]

    db = get_db()
    db.execute(
        """
        INSERT INTO user_profiles (user_id, headline, bio, tags, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            headline = excluded.headline,
            bio = excluded.bio,
            tags = excluded.tags,
            updated_at = CURRENT_TIMESTAMP
        """,
        (g.user["id"], headline, bio, tags),
    )
    db.commit()
    return jsonify({"status": "saved"}), 200


@you_bp.route("/api/you/skills", methods=["POST"])
@login_required
def add_skill():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Skill name is required."}), 400
    proficiency = max(5, min(100, int(data.get("proficiency") or 50)))

    db = get_db()
    cur = db.execute(
        "INSERT INTO skills (user_id, name, proficiency) VALUES (?, ?, ?)",
        (g.user["id"], name, proficiency),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'you', 'skill_added', ?)",
        (g.user["id"], f"Added skill: {name} ({proficiency}%)"),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201


@you_bp.route("/api/you/skills/<int:skill_id>", methods=["DELETE"])
@login_required
def delete_skill(skill_id: int):
    db = get_db()
    db.execute("DELETE FROM skills WHERE id = ? AND user_id = ?", (skill_id, g.user["id"]))
    db.commit()
    return jsonify({"status": "deleted"}), 200
