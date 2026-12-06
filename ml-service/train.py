#IMPORTANT VERY VERY IMPORTANT 

"""
FDA SafeWatch - Random Forest Severity Classifier Training Pipeline
-------------------------------------------------------------------
Trains a scikit-learn Random Forest model on food-safety complaint data.
Calculates macro F1-score, precision, recall, and accuracy on held-out test data.
Saves model pipeline and genuine evaluation metrics to disk.
"""

import json
import os
from datetime import datetime
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "food_safety_complaints.csv")
MODEL_DIR = os.path.join(BASE_DIR, "model")
MODEL_PATH = os.path.join(MODEL_DIR, "rf_model.joblib")
METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")


def train_model():
    os.makedirs(MODEL_DIR, exist_ok=True)

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    df["description"] = df["description"].fillna("").astype(str)
    df["category"] = df["category"].fillna("other").astype(str)

    X = df[["description", "category"]]
    y = df["severity"]

    # Held-out test split (80% train, 20% test, stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # Feature preprocessing
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "text",
                TfidfVectorizer(
                    max_features=1200,
                    ngram_range=(1, 2),
                    stop_words="english",
                    sublinear_tf=True,
                ),
                "description",
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                ["category"],
            ),
        ]
    )

    # Random Forest Classifier Pipeline
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=100,
                    max_depth=16,
                    random_state=42,
                    class_weight="balanced",
                ),
            ),
        ]
    )

    print(f"Training Random Forest on {len(X_train)} samples...")
    pipeline.fit(X_train, y_train)

    print(f"Evaluating model on {len(X_test)} held-out test samples...")
    y_pred = pipeline.predict(X_test)

    # Calculate genuine test evaluation metrics
    accuracy = float(accuracy_score(y_test, y_pred))
    macro_precision, macro_recall, macro_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="macro"
    )
    weighted_precision, weighted_recall, weighted_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted"
    )

    classes = sorted(list(set(y.unique())))
    cm = confusion_matrix(y_test, y_pred, labels=classes).tolist()
    report = classification_report(y_test, y_pred, output_dict=True)

    per_class_metrics = {}
    for c in classes:
        if c in report:
            per_class_metrics[c] = {
                "precision": round(float(report[c]["precision"]), 4),
                "recall": round(float(report[c]["recall"]), 4),
                "f1_score": round(float(report[c]["f1-score"]), 4),
                "support": int(report[c]["support"]),
            }

    metrics_payload = {
        "model_type": "Random Forest Classifier",
        "n_estimators": 100,
        "classes": classes,
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "dataset_info": {
            "total_samples": len(df),
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "dataset_type": "Synthetic calibrated to FDA severity standards",
            "limitation_note": (
                "Trained on synthetic complaint data calibrated to food safety risk guidelines. "
                "Advisory operational triaging tool; does not claim clinical or epidemiological accuracy."
            ),
        },
        "evaluation_metrics": {
            "accuracy": round(accuracy, 4),
            "macro_f1": round(float(macro_f1), 4),
            "macro_precision": round(float(macro_precision), 4),
            "macro_recall": round(float(macro_recall), 4),
            "weighted_f1": round(float(weighted_f1), 4),
            "per_class": per_class_metrics,
            "confusion_matrix": {
                "labels": classes,
                "matrix": cm,
            },
        },
    }

    # Save model and metrics
    joblib.dump(pipeline, MODEL_PATH)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    print("\n=== Model Training & Test Evaluation Complete ===")
    print(f"Accuracy:        {accuracy:.4f}")
    print(f"Macro F1-Score:  {macro_f1:.4f}")
    print(f"Macro Precision: {macro_precision:.4f}")
    print(f"Macro Recall:    {macro_recall:.4f}")
    print(f"Saved model to:  {MODEL_PATH}")
    print(f"Saved metrics to: {METRICS_PATH}")
    return metrics_payload


if __name__ == "__main__":
    train_model()
