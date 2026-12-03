import os
import uuid
from datetime import datetime
from flask import Blueprint, current_app, g, jsonify, render_template, request
from werkzeug.utils import secure_filename

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.document_intelligence.extractor import (
    SUPPORTED_EXTENSIONS,
    extract_text_from_file,
)
from modules.document_intelligence.processor import (
    ask_document,
    convert_to_notes,
    extract_information,
    smart_summary,
    translate_document,
)

doc_intel_bp = Blueprint("doc_intel", __name__)


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def _serialize_doc(row) -> dict:
    return {
        "id": row["id"],
        "filename": row["filename"],
        "file_type": row["file_type"],
        "file_size": row["file_size"],
        "file_size_label": _format_size(row["file_size"]),
        "extraction_status": row["extraction_status"],
        "created_at": row["created_at"],
    }


@doc_intel_bp.route("/module/document-intelligence", methods=["GET"])
@login_required
def document_intelligence_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/document_intelligence.html",
        active_page="document-intelligence",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@doc_intel_bp.route("/api/documents", methods=["GET"])
@login_required
def list_documents():
    q = (request.args.get("q") or "").strip().lower()
    file_type = (request.args.get("type") or "all").strip().lower()

    db = get_db()
    rows = db.execute(
        """
        SELECT id, filename, file_type, file_size, extraction_status, created_at
        FROM documents
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (g.user["id"],),
    ).fetchall()

    docs = []
    for row in rows:
        if q and q not in row["filename"].lower():
            continue
        if file_type != "all":
            if file_type == "images" and row["file_type"] not in ("jpg", "jpeg", "png"):
                continue
            elif file_type != "images" and row["file_type"] != file_type:
                continue
        docs.append(_serialize_doc(row))

    return jsonify({"documents": docs}), 200


@doc_intel_bp.route("/api/documents/upload", methods=["POST"])
@login_required
def upload_documents():
    if "files" not in request.files:
        return jsonify({"error": "No files provided."}), 400

    files = request.files.getlist("files")
    if not files or all(not f.filename for f in files):
        return jsonify({"error": "Please select at least one valid file."}), 400

    user_upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(g.user["id"]))
    os.makedirs(user_upload_dir, exist_ok=True)

    db = get_db()
    uploaded = []
    errors = []

    for file in files:
        original_name = secure_filename(file.filename or "")
        if not original_name or "." not in original_name:
            errors.append(f"Skipped invalid filename: {file.filename}")
            continue

        ext = original_name.rsplit(".", 1)[1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            errors.append(f"Unsupported file type: {original_name}")
            continue

        unique_name = f"{uuid.uuid4().hex}_{original_name}"
        save_path = os.path.join(user_upload_dir, unique_name)
        file.save(save_path)
        size = os.path.getsize(save_path)

        extracted_text, status = extract_text_from_file(save_path, ext)

        cursor = db.execute(
            """
            INSERT INTO documents (user_id, filename, stored_path, file_type, file_size, extracted_text, extraction_status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (g.user["id"], original_name, save_path, ext, size, extracted_text, status),
        )
        doc_id = cursor.lastrowid
        db.execute(
            "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'document-intelligence', 'upload', ?)",
            (g.user["id"], f"Uploaded {original_name}"),
        )
        row = db.execute(
            "SELECT id, filename, file_type, file_size, extraction_status, created_at FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
        uploaded.append(_serialize_doc(row))

    db.commit()

    if not uploaded and errors:
        return jsonify({"error": "; ".join(errors)}), 400

    return jsonify({"uploaded": uploaded, "errors": errors}), 201


@doc_intel_bp.route("/api/documents/<int:doc_id>", methods=["GET"])
@login_required
def get_document(doc_id: int):
    db = get_db()
    row = db.execute(
        """
        SELECT id, filename, file_type, file_size, extracted_text, extraction_status, created_at
        FROM documents
        WHERE id = ? AND user_id = ?
        """,
        (doc_id, g.user["id"]),
    ).fetchone()

    if row is None:
        return jsonify({"error": "Document not found."}), 404

    doc = _serialize_doc(row)
    doc["extracted_text"] = row["extracted_text"] or ""
    doc["word_count"] = len((row["extracted_text"] or "").split())
    return jsonify({"document": doc}), 200


@doc_intel_bp.route("/api/documents/<int:doc_id>", methods=["DELETE"])
@login_required
def delete_document(doc_id: int):
    db = get_db()
    row = db.execute(
        "SELECT id, filename, stored_path FROM documents WHERE id = ? AND user_id = ?",
        (doc_id, g.user["id"]),
    ).fetchone()

    if row is None:
        return jsonify({"error": "Document not found."}), 404

    if row["stored_path"] and os.path.exists(row["stored_path"]):
        try:
            os.remove(row["stored_path"])
        except OSError:
            pass

    db.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, g.user["id"]))
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'document-intelligence', 'delete', ?)",
        (g.user["id"], f"Deleted {row['filename']}"),
    )
    db.commit()
    return jsonify({"status": "deleted"}), 200


@doc_intel_bp.route("/api/documents/<int:doc_id>/process", methods=["POST"])
@login_required
def process_document(doc_id: int):
    db = get_db()
    row = db.execute(
        "SELECT id, filename, extracted_text FROM documents WHERE id = ? AND user_id = ?",
        (doc_id, g.user["id"]),
    ).fetchone()

    if row is None:
        return jsonify({"error": "Document not found."}), 404

    data = request.get_json(silent=True) or {}
    action = data.get("action")
    text = row["extracted_text"] or ""
    filename = row["filename"]

    if action == "summary":
        result = smart_summary(text, filename)
    elif action == "extract":
        result = extract_information(text, filename)
    elif action == "ask":
        result = ask_document(text, filename, data.get("question", ""))
    elif action == "translate":
        result = translate_document(text, filename, data.get("target_lang", "Hindi"))
    elif action == "notes":
        result = convert_to_notes(text, filename)
    else:
        return jsonify({"error": "Unsupported document action."}), 400

    return jsonify({"result": result}), 200
