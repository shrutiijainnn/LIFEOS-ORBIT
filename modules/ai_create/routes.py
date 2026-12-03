import os
from datetime import datetime
from flask import Blueprint, current_app, g, jsonify, render_template, request, send_file

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.ai_create.generator import generate_creation_asset

ai_create_bp = Blueprint("ai_create", __name__)


def _user_creations_dir() -> str:
    return os.path.join(current_app.config["UPLOAD_FOLDER"], str(g.user["id"]), "creations")


def _serialize_creation(row) -> dict:
    d = dict(row)
    has_visual = bool(d.get("file_path") and d["output_type"] in ("image", "graphic"))
    d["file_url"] = f"/api/create/file/{d['id']}" if has_visual else ""
    d["download_url"] = f"/api/create/file/{d['id']}?download=1" if d.get("file_path") else ""
    return d


@ai_create_bp.route("/module/ai-create", methods=["GET"])
@login_required
def ai_create_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/ai_create.html",
        active_page="ai-create",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@ai_create_bp.route("/api/create/list", methods=["GET"])
@login_required
def list_creations():
    filter_type = (request.args.get("filter") or "all").strip().lower()
    db = get_db()
    rows = db.execute(
        """
        SELECT id, title, category, output_type, style, aspect_ratio, prompt, output_content, file_path, is_favorite, created_at
        FROM ai_creations
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 40
        """,
        (g.user["id"],),
    ).fetchall()

    items = [_serialize_creation(r) for r in rows]
    if filter_type == "images":
        items = [i for i in items if i["output_type"] == "image"]
    elif filter_type == "videos":
        items = [i for i in items if i["output_type"] == "video"]
    elif filter_type == "graphics":
        items = [i for i in items if i["output_type"] == "graphic"]
    elif filter_type == "content":
        items = [i for i in items if i["output_type"] == "content"]
    elif filter_type == "favorites":
        items = [i for i in items if i["is_favorite"] == 1]

    return jsonify({"creations": items}), 200


@ai_create_bp.route("/api/create/generate", methods=["POST"])
@login_required
def generate_creation():
    if request.content_type and "multipart/form-data" in request.content_type:
        prompt = (request.form.get("prompt") or "").strip()
        category = (request.form.get("category") or "Generate Image").strip()
        output_type = (request.form.get("output_type") or "image").strip().lower()
        style = (request.form.get("style") or "Modern").strip()
        aspect_ratio = (request.form.get("aspect_ratio") or "16:9").strip()
        ref_file = request.files.get("reference_image")
        ref_note = f"User attached reference file: {ref_file.filename}" if ref_file and ref_file.filename else ""
    else:
        data = request.get_json(silent=True) or {}
        prompt = (data.get("prompt") or "").strip()
        category = (data.get("category") or "Generate Image").strip()
        output_type = (data.get("output_type") or "content").strip().lower()
        style = (data.get("style") or data.get("tone") or "Modern").strip()
        aspect_ratio = (data.get("aspect_ratio") or "16:9").strip()
        ref_note = ""

    if not prompt:
        return jsonify({"error": "Please describe what you want to create."}), 400

    if output_type not in ("image", "graphic", "video", "content"):
        output_type = "content"

    asset = generate_creation_asset(
        user_dir=_user_creations_dir(),
        prompt=prompt,
        category=category,
        output_type=output_type,
        style=style,
        aspect_ratio=aspect_ratio,
        reference_note=ref_note,
    )

    title = prompt[:55] + ("..." if len(prompt) > 55 else "")
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO ai_creations (user_id, title, category, output_type, style, aspect_ratio, prompt, output_content, file_path)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            g.user["id"],
            title,
            category,
            output_type,
            style,
            aspect_ratio,
            prompt,
            asset["output_content"],
            asset["file_path"],
        ),
    )
    creation_id = cur.lastrowid
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'ai-create', 'generated', ?)",
        (g.user["id"], f"Created {category}: {title}"),
    )
    db.commit()

    row = db.execute(
        "SELECT id, title, category, output_type, style, aspect_ratio, prompt, output_content, file_path, is_favorite, created_at FROM ai_creations WHERE id = ?",
        (creation_id,),
    ).fetchone()
    out = _serialize_creation(row)
    out["engine"] = asset["engine"]
    return jsonify({"creation": out}), 201


@ai_create_bp.route("/api/create/file/<int:item_id>", methods=["GET"])
@login_required
def serve_creation_file(item_id: int):
    db = get_db()
    row = db.execute(
        "SELECT id, title, file_path FROM ai_creations WHERE id = ? AND user_id = ?",
        (item_id, g.user["id"]),
    ).fetchone()
    if row is None or not row["file_path"] or not os.path.exists(row["file_path"]):
        return jsonify({"error": "Creation file not found."}), 404

    as_download = request.args.get("download") == "1"
    ext = row["file_path"].rsplit(".", 1)[-1].lower()
    mime = "image/svg+xml" if ext == "svg" else ("image/png" if ext == "png" else "text/markdown")
    return send_file(
        row["file_path"],
        mimetype=mime,
        as_attachment=as_download,
        download_name=f"lifeos_creation_{item_id}.{ext}",
    )


@ai_create_bp.route("/api/create/<int:item_id>/favorite", methods=["POST"])
@login_required
def toggle_favorite(item_id: int):
    db = get_db()
    row = db.execute(
        "SELECT is_favorite FROM ai_creations WHERE id = ? AND user_id = ?",
        (item_id, g.user["id"]),
    ).fetchone()
    if row is None:
        return jsonify({"error": "Not found."}), 404
    new_val = 0 if row["is_favorite"] else 1
    db.execute("UPDATE ai_creations SET is_favorite = ? WHERE id = ? AND user_id = ?", (new_val, item_id, g.user["id"]))
    db.commit()
    return jsonify({"is_favorite": new_val}), 200


@ai_create_bp.route("/api/create/<int:item_id>", methods=["DELETE"])
@login_required
def delete_creation(item_id: int):
    db = get_db()
    row = db.execute(
        "SELECT file_path FROM ai_creations WHERE id = ? AND user_id = ?",
        (item_id, g.user["id"]),
    ).fetchone()
    if row and row["file_path"] and os.path.exists(row["file_path"]):
        try:
            os.remove(row["file_path"])
        except OSError:
            pass
    db.execute("DELETE FROM ai_creations WHERE id = ? AND user_id = ?", (item_id, g.user["id"]))
    db.commit()
    return jsonify({"status": "deleted"}), 200
