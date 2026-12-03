import json
import os
import uuid
from datetime import datetime
from flask import Blueprint, current_app, g, jsonify, render_template, request
from werkzeug.utils import secure_filename

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.predictive_analysis.ml_engine import (
    SAMPLE_DATASET_CATALOG,
    get_sample_dataframe,
    load_dataframe_from_bytes,
    predict_what_if,
    run_ml_pipeline,
)

predictive_bp = Blueprint("predictive", __name__)


def _user_dataset_dir() -> str:
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], str(g.user["id"]), "datasets")
    os.makedirs(path, exist_ok=True)
    return path


@predictive_bp.route("/module/predictive-analysis", methods=["GET"])
@login_required
def predictive_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/predictive_analysis.html",
        active_page="predictive-analysis",
        modules=LIFEOS_MODULES,
        samples=SAMPLE_DATASET_CATALOG,
        today_label=today_label,
    )


@predictive_bp.route("/api/predictive/analyze", methods=["POST"])
@login_required
def analyze_dataset():
    sample_key = (request.form.get("sample_key") or "").strip()
    prediction_type = (request.form.get("prediction_type") or "Auto Discover").strip()
    goal_text = (request.form.get("goal_text") or "").strip()
    target_col = (request.form.get("target_col") or "").strip() or None

    dataset_token = ""
    is_sample = False
    dataset_name = ""

    try:
        if sample_key:
            df, meta = get_sample_dataframe(sample_key)
            if df is None:
                return jsonify({"error": "Unknown sample dataset."}), 400
            is_sample = True
            dataset_name = meta["name"]
            if not target_col:
                target_col = meta["target_col"]
        elif "file" in request.files and request.files["file"].filename:
            uploaded = request.files["file"]
            safe_name = secure_filename(uploaded.filename)
            raw_bytes = uploaded.read()
            df = load_dataframe_from_bytes(raw_bytes, safe_name)
            dataset_name = safe_name
            dataset_token = f"{uuid.uuid4().hex}_{safe_name}"
            save_path = os.path.join(_user_dataset_dir(), dataset_token)
            with open(save_path, "wb") as f:
                f.write(raw_bytes)
        else:
            return jsonify({"error": "Please upload a CSV/JSON dataset or select a sample dataset."}), 400
    except Exception as exc:
        return jsonify({"error": f"Could not read dataset: {exc}"}), 400

    try:
        result = run_ml_pipeline(df, target_col=target_col, goal_text=goal_text)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    if not result.get("suitable"):
        return jsonify(result), 200

    db = get_db()
    db.execute(
        """
        INSERT INTO prediction_runs
            (user_id, dataset_name, is_sample, prediction_type, task_type, target_column, best_model, metrics_json, row_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            g.user["id"],
            dataset_name,
            1 if is_sample else 0,
            prediction_type,
            result["task_type"],
            result["target_column"],
            result["best_model"],
            json.dumps(result["best_metrics"]),
            result["profile"]["rows"],
        ),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'predictive-analysis', 'train', ?)",
        (g.user["id"], f"Trained {result['best_model']} on {dataset_name}"),
    )
    db.commit()

    result["dataset_name"] = dataset_name
    result["is_sample"] = is_sample
    result["sample_key"] = sample_key
    result["dataset_token"] = dataset_token
    result["columns_list"] = [c["name"] for c in result["profile"]["columns"]]
    return jsonify(result), 200


@predictive_bp.route("/api/predictive/what-if", methods=["POST"])
@login_required
def what_if_scenario():
    data = request.get_json(silent=True) or {}
    sample_key = (data.get("sample_key") or "").strip()
    dataset_token = secure_filename(data.get("dataset_token") or "")
    target_col = data.get("target_col")
    task_type = data.get("task_type")
    best_model = data.get("best_model")
    baseline_inputs = data.get("baseline_inputs") or {}
    scenario_inputs = data.get("scenario_inputs") or {}

    if sample_key:
        df, _ = get_sample_dataframe(sample_key)
    elif dataset_token:
        path = os.path.join(_user_dataset_dir(), dataset_token)
        if not os.path.exists(path):
            return jsonify({"error": "Dataset session expired. Please re-upload your file."}), 404
        with open(path, "rb") as f:
            df = load_dataframe_from_bytes(f.read(), dataset_token)
    else:
        return jsonify({"error": "Missing dataset reference."}), 400

    if df is None or not target_col or not task_type:
        return jsonify({"error": "Invalid what-if parameters."}), 400

    try:
        out = predict_what_if(df, target_col, task_type, best_model, baseline_inputs, scenario_inputs)
        return jsonify(out), 200
    except Exception as exc:
        return jsonify({"error": f"Scenario prediction failed: {exc}"}), 400


@predictive_bp.route("/api/predictive/history", methods=["GET"])
@login_required
def prediction_history():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, dataset_name, is_sample, prediction_type, task_type, target_column, best_model, metrics_json, row_count, created_at
        FROM prediction_runs
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 10
        """,
        (g.user["id"],),
    ).fetchall()
    history = []
    for r in rows:
        item = dict(r)
        item["metrics"] = json.loads(item.pop("metrics_json"))
        history.append(item)
    return jsonify({"history": history}), 200
