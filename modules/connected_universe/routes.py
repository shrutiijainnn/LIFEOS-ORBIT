from datetime import datetime
from flask import Blueprint, g, jsonify, render_template

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES

universe_bp = Blueprint("connected_universe", __name__)


@universe_bp.route("/module/connected-universe", methods=["GET"])
@login_required
def universe_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/connected_universe.html",
        active_page="connected-universe",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@universe_bp.route("/api/universe/graph", methods=["GET"])
@login_required
def universe_graph():
    db = get_db()
    uid = g.user["id"]

    goals = db.execute("SELECT id, title FROM goals WHERE user_id = ? LIMIT 8", (uid,)).fetchall()
    docs = db.execute("SELECT id, filename FROM documents WHERE user_id = ? LIMIT 8", (uid,)).fetchall()
    tasks = db.execute("SELECT id, title FROM tasks WHERE user_id = ? LIMIT 8", (uid,)).fetchall()
    skills = db.execute("SELECT id, name FROM skills WHERE user_id = ? LIMIT 8", (uid,)).fetchall()
    creations = db.execute("SELECT id, title FROM ai_creations WHERE user_id = ? LIMIT 8", (uid,)).fetchall()
    focus_cnt = db.execute("SELECT COUNT(*) FROM focus_sessions WHERE user_id = ?", (uid,)).fetchone()[0]
    mood_cnt = db.execute("SELECT COUNT(*) FROM mood_logs WHERE user_id = ?", (uid,)).fetchone()[0]
    ml_cnt = db.execute("SELECT COUNT(*) FROM prediction_runs WHERE user_id = ?", (uid,)).fetchone()[0]
    chat_cnt = db.execute("SELECT COUNT(*) FROM lia_chats WHERE user_id = ?", (uid,)).fetchone()[0]

    activity = [
        dict(r)
        for r in db.execute(
            "SELECT module_slug, summary, created_at FROM activity_logs WHERE user_id = ? ORDER BY id DESC LIMIT 6",
            (uid,),
        ).fetchall()
    ]

    nodes = [
        {"id": "goals", "label": "Goals", "count": len(goals), "color": "#ec4899", "bg": "rose", "icon": "🎯", "route": "/module/life-compass", "strength": "strong"},
        {"id": "skills", "label": "Skills", "count": len(skills), "color": "#06b6d4", "bg": "sky", "icon": "📊", "route": "/module/you", "strength": "strong"},
        {"id": "projects", "label": "ML & Projects", "count": ml_cnt, "color": "#f59e0b", "bg": "peach", "icon": "💼", "route": "/module/predictive-analysis", "strength": "moderate"},
        {"id": "ideas", "label": "AI Ideas", "count": len(creations), "color": "#fbbf24", "bg": "peach", "icon": "💡", "route": "/module/ai-create", "strength": "moderate"},
        {"id": "lia", "label": "LIA Chats", "count": chat_cnt, "color": "#ec4899", "bg": "rose", "icon": "🤖", "route": "/module/lia-space", "strength": "new"},
        {"id": "tasks", "label": "Tasks", "count": len(tasks), "color": "#10b981", "bg": "mint", "icon": "✅", "route": "/module/life-compass", "strength": "strong"},
        {"id": "wellness", "label": "Focus & Mood", "count": focus_cnt + mood_cnt, "color": "#a855f7", "bg": "lavender", "icon": "🌱", "route": "/module/focus-bloom", "strength": "strong"},
        {"id": "documents", "label": "Documents", "count": len(docs), "color": "#6366f1", "bg": "indigo", "icon": "📄", "route": "/module/document-intelligence", "strength": "strong"},
    ]

    key_connections = []
    if goals or docs:
        g_title = goals[0]["title"] if goals else "Active Goals"
        key_connections.append(
            {
                "icon": "🎯",
                "bg": "rose",
                "title": "Goals ↔ Documents",
                "detail": f"'{g_title}' connects with {len(docs)} document(s) and {len(skills)} skill(s).",
                "route": "/module/document-intelligence",
            }
        )
    if skills or docs:
        s_title = skills[0]["name"] if skills else "Core Skills"
        key_connections.append(
            {
                "icon": "📄",
                "bg": "sky",
                "title": f"Documents ↔ {s_title}",
                "detail": f"{len(docs)} uploaded document(s) support your skill growth & placement prep.",
                "route": "/module/you",
            }
        )
    if creations or tasks:
        key_connections.append(
            {
                "icon": "💡",
                "bg": "peach",
                "title": "AI Create ↔ Tasks",
                "detail": f"{len(creations)} AI creation(s) linked with {len(tasks)} actionable task(s).",
                "route": "/module/ai-create",
            }
        )
    if focus_cnt or mood_cnt:
        key_connections.append(
            {
                "icon": "🌱",
                "bg": "lavender",
                "title": "Focus Sessions ↔ Mood Quest",
                "detail": f"{focus_cnt} focus session(s) balanced with {mood_cnt} mood check-in(s).",
                "route": "/module/focus-bloom",
            }
        )
    if ml_cnt or chat_cnt:
        key_connections.append(
            {
                "icon": "🤖",
                "bg": "indigo",
                "title": "LIA Space ↔ Predictive Analysis",
                "detail": f"{chat_cnt} LIA conversation(s) and {ml_cnt} ML prediction run(s).",
                "route": "/module/predictive-analysis",
            }
        )

    cross_links = [
        {"icon": "📄", "bg": "sky", "title": "Documents → Goals", "sub": "Notes, PDFs & study material", "count": len(docs), "route": "/module/document-intelligence"},
        {"icon": "📊", "bg": "mint", "title": "Skills → Creations", "sub": "Skills powering AI outputs", "count": len(skills), "route": "/module/you"},
        {"icon": "✅", "bg": "lavender", "title": "Tasks → Focus Bloom", "sub": "Daily tasks in focus blocks", "count": len(tasks), "route": "/module/focus-bloom"},
        {"icon": "📈", "bg": "peach", "title": "Datasets → Insights", "sub": "Real ML evaluation runs", "count": ml_cnt, "route": "/module/predictive-analysis"},
        {"icon": "💬", "bg": "rose", "title": "LIA → Knowledge Hub", "sub": "Context-aware conversations", "count": chat_cnt, "route": "/module/lia-space"},
    ]

    return jsonify(
        {
            "hub_label": g.user["full_name"].split(" ")[0],
            "nodes": nodes,
            "key_connections": key_connections,
            "cross_links": cross_links,
            "activity": activity,
        }
    ), 200
