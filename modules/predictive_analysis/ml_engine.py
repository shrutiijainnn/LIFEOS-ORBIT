import io
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from modules.document_intelligence.processor import _call_gemini


SAMPLE_DATASET_CATALOG = {
    "study_performance": {
        "name": "Student Study Performance (Sample)",
        "prediction_type": "Study Performance",
        "target_col": "exam_score",
        "description": "60 student records with study hours, sleep, attendance, practice tests, and exam_score.",
    },
    "habit_completion": {
        "name": "Habit & Focus Consistency (Sample)",
        "prediction_type": "Productivity & Habits",
        "target_col": "goal_achieved",
        "description": "60 daily habit logs predicting goal_achieved (Yes/No) from focus minutes, breaks, and mood.",
    },
    "expense_forecast": {
        "name": "Monthly Expense Tracker (Sample)",
        "prediction_type": "Finance & Expense",
        "target_col": "monthly_savings",
        "description": "60 monthly records predicting monthly_savings from income, fixed_costs, and discretionary_spend.",
    },
}


def get_sample_dataframe(sample_key: str) -> tuple[pd.DataFrame, dict] | tuple[None, None]:
    if sample_key not in SAMPLE_DATASET_CATALOG:
        return None, None

    rng = np.random.default_rng(42)
    n = 60

    if sample_key == "study_performance":
        study_hours = np.round(rng.uniform(1.0, 8.5, n), 1)
        sleep_hours = np.round(rng.uniform(5.0, 8.5, n), 1)
        attendance = np.round(rng.uniform(60, 100, n), 0)
        practice_tests = rng.integers(0, 8, n)
        noise = rng.normal(0, 4.0, n)
        exam_score = np.clip(
            np.round(32 + study_hours * 5.8 + sleep_hours * 1.8 + attendance * 0.18 + practice_tests * 1.9 + noise, 1),
            20,
            100,
        )
        df = pd.DataFrame(
            {
                "study_hours": study_hours,
                "sleep_hours": sleep_hours,
                "attendance_pct": attendance,
                "practice_tests": practice_tests,
                "exam_score": exam_score,
            }
        )
        return df, SAMPLE_DATASET_CATALOG[sample_key]

    if sample_key == "habit_completion":
        focus_mins = rng.integers(15, 180, n)
        distractions = rng.integers(0, 8, n)
        energy_level = rng.integers(1, 11, n)
        task_complexity = rng.choice(["Low", "Medium", "High"], size=n)
        score = focus_mins * 0.04 - distractions * 0.5 + energy_level * 0.45
        goal_achieved = np.where(score >= 4.2, "Yes", "No")
        df = pd.DataFrame(
            {
                "focus_minutes": focus_mins,
                "distractions": distractions,
                "energy_level": energy_level,
                "task_complexity": task_complexity,
                "goal_achieved": goal_achieved,
            }
        )
        return df, SAMPLE_DATASET_CATALOG[sample_key]

    # expense_forecast
    income = np.round(rng.uniform(25000, 95000, n), -2)
    fixed_costs = np.round(income * rng.uniform(0.35, 0.55, n), -2)
    discretionary = np.round(income * rng.uniform(0.10, 0.35, n), -2)
    savings = np.round(income - fixed_costs - discretionary + rng.normal(0, 800, n), 0)
    df = pd.DataFrame(
        {
            "monthly_income": income,
            "fixed_costs": fixed_costs,
            "discretionary_spend": discretionary,
            "monthly_savings": savings,
        }
    )
    return df, SAMPLE_DATASET_CATALOG[sample_key]


def load_dataframe_from_bytes(raw_bytes: bytes, filename: str) -> pd.DataFrame:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "csv":
        return pd.read_csv(io.BytesIO(raw_bytes))
    if ext == "json":
        return pd.read_json(io.BytesIO(raw_bytes))
    raise ValueError("Supported dataset formats are CSV and JSON.")


def profile_dataframe(df: pd.DataFrame) -> dict:
    rows, cols = df.shape
    missing_total = int(df.isna().sum().sum())
    columns_info = []
    for col in df.columns:
        dtype = "numeric" if pd.api.types.is_numeric_dtype(df[col]) else "categorical"
        columns_info.append(
            {
                "name": str(col),
                "dtype": dtype,
                "missing": int(df[col].isna().sum()),
                "unique": int(df[col].nunique(dropna=True)),
            }
        )

    suitable = True
    reason = "Dataset is suitable for Machine Learning analysis."
    if rows < 15 or cols < 2:
        suitable = False
        reason = "Not enough suitable historical data for a reliable prediction (requires at least 15 rows and 2 columns)."

    return {
        "rows": int(rows),
        "cols": int(cols),
        "missing_total": missing_total,
        "columns": columns_info,
        "suitable": suitable,
        "reason": reason,
    }


def _detect_task_and_target(df: pd.DataFrame, target_col: str | None) -> tuple[str, str]:
    if target_col and target_col in df.columns:
        chosen = target_col
    else:
        valid_cols = [c for c in df.columns if df[c].nunique(dropna=True) > 1]
        if not valid_cols:
            raise ValueError("Not enough suitable historical data for a reliable prediction.")
        chosen = valid_cols[-1]

    series = df[chosen].dropna()
    if series.nunique() < 2:
        raise ValueError(f"Target column '{chosen}' has fewer than 2 unique values.")

    if pd.api.types.is_numeric_dtype(series):
        if pd.api.types.is_bool_dtype(series) or series.nunique() <= 8:
            return chosen, "classification"
        return chosen, "regression"
    return chosen, "classification"


def _build_preprocessor(X: pd.DataFrame) -> tuple[ColumnTransformer, list[str], list[str]]:
    num_cols = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat_cols = [c for c in X.columns if c not in num_cols]

    transformers = []
    if num_cols:
        transformers.append(
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                num_cols,
            )
        )
    if cat_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                cat_cols,
            )
        )
    return ColumnTransformer(transformers=transformers), num_cols, cat_cols


def run_ml_pipeline(df: pd.DataFrame, target_col: str | None = None, goal_text: str = "") -> dict:
    profile = profile_dataframe(df)
    if not profile["suitable"]:
        return {"suitable": False, "profile": profile, "error": profile["reason"]}

    chosen_target, task_type = _detect_task_and_target(df, target_col)
    clean_df = df.dropna(subset=[chosen_target]).copy()
    if len(clean_df) < 15:
        return {
            "suitable": False,
            "profile": profile,
            "error": "Not enough suitable historical data for a reliable prediction after removing missing target rows.",
        }

    X = clean_df.drop(columns=[chosen_target])
    y = clean_df[chosen_target]

    # Drop high-cardinality ID-like columns
    drop_cols = [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c]) and X[c].nunique() > 0.8 * len(X)]
    if drop_cols:
        X = X.drop(columns=drop_cols)

    if X.shape[1] == 0:
        return {
            "suitable": False,
            "profile": profile,
            "error": "Not enough usable feature columns for training.",
        }

    preprocessor, num_cols, cat_cols = _build_preprocessor(X)

    stratify = y if (task_type == "classification" and y.value_counts().min() >= 2) else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=stratify
    )

    results = []
    if task_type == "classification":
        candidates = [
            ("Logistic Regression", LogisticRegression(max_iter=1000)),
            ("Decision Tree", DecisionTreeClassifier(random_state=42, max_depth=6)),
            ("Random Forest", RandomForestClassifier(n_estimators=80, random_state=42)),
        ]
        for name, est in candidates:
            pipe = Pipeline([("prep", preprocessor), ("model", est)])
            pipe.fit(X_train, y_train)
            preds = pipe.predict(X_test)
            acc = float(accuracy_score(y_test, preds))
            prec = float(precision_score(y_test, preds, average="weighted", zero_division=0))
            rec = float(recall_score(y_test, preds, average="weighted", zero_division=0))
            f1 = float(f1_score(y_test, preds, average="weighted", zero_division=0))
            cm = confusion_matrix(y_test, preds).tolist()
            results.append(
                {
                    "model": name,
                    "score": round(f1, 4),
                    "metrics": {
                        "accuracy": round(acc, 4),
                        "precision": round(prec, 4),
                        "recall": round(rec, 4),
                        "f1_score": round(f1, 4),
                        "confusion_matrix": cm,
                    },
                }
            )
        best = max(results, key=lambda r: r["score"])
    else:
        candidates = [
            ("Linear Regression", LinearRegression()),
            ("Decision Tree", DecisionTreeRegressor(random_state=42, max_depth=6)),
            ("Random Forest", RandomForestRegressor(n_estimators=80, random_state=42)),
        ]
        for name, est in candidates:
            pipe = Pipeline([("prep", preprocessor), ("model", est)])
            pipe.fit(X_train, y_train)
            preds = pipe.predict(X_test)
            mae = float(mean_absolute_error(y_test, preds))
            mse = float(mean_squared_error(y_test, preds))
            rmse = float(np.sqrt(mse))
            r2 = float(r2_score(y_test, preds))
            results.append(
                {
                    "model": name,
                    "score": round(r2, 4),
                    "metrics": {
                        "mae": round(mae, 4),
                        "mse": round(mse, 4),
                        "rmse": round(rmse, 4),
                        "r2_score": round(r2, 4),
                    },
                }
            )
        best = max(results, key=lambda r: r["score"])

    # Baseline feature schema for What-If Scenario Analysis
    feature_schema = []
    for col in X.columns:
        if col in num_cols:
            feature_schema.append(
                {
                    "name": str(col),
                    "dtype": "numeric",
                    "default": round(float(X[col].median()), 2),
                    "min": round(float(X[col].min()), 2),
                    "max": round(float(X[col].max()), 2),
                }
            )
        else:
            opts = [str(v) for v in X[col].dropna().unique().tolist()[:12]]
            feature_schema.append(
                {
                    "name": str(col),
                    "dtype": "categorical",
                    "default": str(X[col].mode().iloc[0]) if not X[col].mode().empty else (opts[0] if opts else ""),
                    "options": opts,
                }
            )

    explanation = _explain_ml_result(chosen_target, task_type, best, len(clean_df), goal_text)

    return {
        "suitable": True,
        "profile": profile,
        "target_column": str(chosen_target),
        "task_type": task_type,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "best_model": best["model"],
        "best_metrics": best["metrics"],
        "model_comparison": results,
        "feature_schema": feature_schema,
        "explanation": explanation,
    }


def predict_what_if(
    df: pd.DataFrame,
    target_col: str,
    task_type: str,
    best_model_name: str,
    baseline_inputs: dict,
    scenario_inputs: dict,
) -> dict:
    clean_df = df.dropna(subset=[target_col]).copy()
    X = clean_df.drop(columns=[target_col])
    y = clean_df[target_col]

    drop_cols = [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c]) and X[c].nunique() > 0.8 * len(X)]
    if drop_cols:
        X = X.drop(columns=drop_cols)

    preprocessor, num_cols, _ = _build_preprocessor(X)
    model_map = {
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "Decision Tree": DecisionTreeClassifier(random_state=42, max_depth=6)
        if task_type == "classification"
        else DecisionTreeRegressor(random_state=42, max_depth=6),
        "Random Forest": RandomForestClassifier(n_estimators=80, random_state=42)
        if task_type == "classification"
        else RandomForestRegressor(n_estimators=80, random_state=42),
        "Linear Regression": LinearRegression(),
    }
    est = model_map.get(best_model_name)
    if est is None:
        est = RandomForestClassifier(n_estimators=80, random_state=42) if task_type == "classification" else RandomForestRegressor(n_estimators=80, random_state=42)

    pipe = Pipeline([("prep", preprocessor), ("model", est)])
    pipe.fit(X, y)

    def _to_row(inputs: dict) -> pd.DataFrame:
        row = {}
        for col in X.columns:
            val = inputs.get(col)
            if col in num_cols:
                row[col] = float(val) if val not in (None, "") else float(X[col].median())
            else:
                row[col] = str(val) if val not in (None, "") else str(X[col].mode().iloc[0])
        return pd.DataFrame([row])

    base_pred = pipe.predict(_to_row(baseline_inputs))[0]
    scen_pred = pipe.predict(_to_row(scenario_inputs))[0]

    if task_type == "regression":
        base_val = round(float(base_pred), 2)
        scen_val = round(float(scen_pred), 2)
        delta = round(scen_val - base_val, 2)
        return {
            "task_type": task_type,
            "baseline_prediction": base_val,
            "scenario_prediction": scen_val,
            "delta": delta,
        }

    return {
        "task_type": task_type,
        "baseline_prediction": str(base_pred),
        "scenario_prediction": str(scen_pred),
        "changed": str(base_pred) != str(scen_pred),
    }


def _explain_ml_result(target_col: str, task_type: str, best: dict, row_count: int, goal_text: str) -> str:
    metrics_str = json.dumps(best["metrics"])
    prompt = (
        f"You are explaining a real Scikit-learn Machine Learning result to a student/user. "
        f"Do NOT invent any numbers. Use ONLY these verified results:\n"
        f"- Target: {target_col}\n"
        f"- Task: {task_type}\n"
        f"- Dataset rows used: {row_count}\n"
        f"- Best Model: {best['model']}\n"
        f"- Measured Metrics: {metrics_str}\n"
        f"- User Goal: {goal_text or 'General data exploration'}\n\n"
        f"Write 3 short, clear bullet points explaining what this means and any limitation."
    )
    ai_out, _ = _call_gemini(prompt)
    if ai_out:
        return ai_out

    return (
        f"• Task identified: {task_type.title()} predicting '{target_col}' across {row_count} valid rows.\n"
        f"• Top performing model on 20% holdout test split: {best['model']}.\n"
        f"• Measured evaluation metrics: {metrics_str}. Use the What-If simulator below to test feature changes."
    )
