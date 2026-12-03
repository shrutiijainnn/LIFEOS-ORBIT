from datetime import datetime
from flask import Blueprint, abort, g, jsonify, render_template, request

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES, get_module_by_slug

core_bp = Blueprint("core", __name__)
@core_bp.route("/", methods=["GET"])
def intro_page():
    return render_template("intro.html")

@core_bp.route("/home", methods=["GET"])
@login_required
def home():
    db = get_db()
    recent_activity = db.execute(
        """
        SELECT module_slug, action, summary, created_at
        FROM activity_logs
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """,
        (g.user["id"],),
    ).fetchall()

    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "home.html",
        active_page="home",
        modules=LIFEOS_MODULES,
        recent_activity=[dict(row) for row in recent_activity],
        today_label=today_label,
    )


@core_bp.route("/module/<slug>", methods=["GET"])
@login_required
def module_view(slug: str):
    mod = get_module_by_slug(slug)
    if mod is None:
        abort(404)

    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "module_stub.html",
        active_page=slug,
        modules=LIFEOS_MODULES,
        module=mod,
        today_label=today_label,
    )


@core_bp.route("/settings", methods=["GET"])
@login_required
def settings_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "settings.html",
        active_page="settings",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@core_bp.route("/api/search", methods=["GET"])
@login_required
def api_search():
    query = (request.args.get("q") or "").strip().lower()
    if not query:
        return jsonify({"results": []}), 200

    matches = []
    for mod in LIFEOS_MODULES:
        haystack = f"{mod['name']} {mod['tagline']} {mod['description']}".lower()
        if query in haystack:
            matches.append(
                {
                    "type": "module",
                    "title": mod["name"],
                    "subtitle": mod["tagline"],
                    "route": mod["route"],
                    "accent": mod["accent"],
                }
            )
    return jsonify({"results": matches}), 200


@core_bp.route("/api/notifications", methods=["GET"])
@login_required
def api_notifications():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, title, message, module_slug, is_read, created_at
        FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 15
        """,
        (g.user["id"],),
    ).fetchall()
    unread_count = sum(1 for r in rows if r["is_read"] == 0)
    return jsonify({"notifications": [dict(r) for r in rows], "unread_count": unread_count}), 200


@core_bp.route("/api/notifications/read", methods=["POST"])
@login_required
def api_notifications_read():
    db = get_db()
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (g.user["id"],))
    db.commit()
    return jsonify({"status": "ok"}), 200


@core_bp.route("/api/preferences/theme", methods=["POST"])
@login_required
def api_set_theme():
    data = request.get_json(silent=True) or {}
    theme = data.get("theme")
    if theme not in ("light", "dark"):
        return jsonify({"error": "Invalid theme value."}), 400

    db = get_db()
    db.execute(
        """
        INSERT INTO user_preferences (user_id, theme, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET theme = excluded.theme, updated_at = CURRENT_TIMESTAMP
        """,
        (g.user["id"], theme),
    )
    db.commit()
    return jsonify({"theme": theme}), 200


@core_bp.route("/api/preferences/sidebar", methods=["POST"])
@login_required
def api_set_sidebar():
    data = request.get_json(silent=True) or {}
    state = data.get("sidebar_state")
    if state not in ("open", "collapsed"):
        return jsonify({"error": "Invalid sidebar state."}), 400

    db = get_db()
    db.execute(
        """
        INSERT INTO user_preferences (user_id, sidebar_state, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET sidebar_state = excluded.sidebar_state, updated_at = CURRENT_TIMESTAMP
        """,
        (g.user["id"], state),
    )
    db.commit()
    return jsonify({"sidebar_state": state}), 200


@core_bp.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "healthy", "app": "LIFEOS ORBIT"}), 200
