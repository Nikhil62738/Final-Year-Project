"""Persisted Decision Tree inference used only by the protected Analytics API."""
import json
import os
from collections import Counter
import joblib
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "model")
MANIFEST_PATH = os.path.join(MODEL_DIR, "decision_tree_metrics.json")
MODEL_FILES = {"status": "status_decision_tree.joblib", "type": "type_decision_tree.joblib", "risk": "risk_decision_tree.joblib"}
RF_MODEL_PATH = os.path.join(MODEL_DIR, "rf_model.joblib")
RF_METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")
# Forecasting should never delay the rest of the analytics response.  A year
# gives the model enough recent seasonality while keeping ARIMA bounded for a
# district that has an old or malformed historical date.
FORECAST_HISTORY_DAYS = 365

class DecisionTreeAnalyticsService:
    def __init__(self):
        self.models, self.manifest, self.rf_model, self.rf_metrics = {}, {"models": {}}, None, None
        self.load_artifacts()

    def load_artifacts(self):
        if os.path.exists(MANIFEST_PATH):
            with open(MANIFEST_PATH, encoding="utf-8") as handle: self.manifest = json.load(handle)
        for name, filename in MODEL_FILES.items():
            try: self.models[name] = joblib.load(os.path.join(MODEL_DIR, filename))
            except Exception: pass
        try: self.rf_model = joblib.load(RF_MODEL_PATH)
        except Exception: pass
        try:
            with open(RF_METRICS_PATH, encoding="utf-8") as handle: self.rf_metrics = json.load(handle)
        except Exception: pass

    def severity_analytics(self, rows):
        """Preserve the original Random Forest severity dashboard contract."""
        if self.rf_model is None:
            return {"severity_status": "unavailable", "model_name": "Random Forest Severity Classifier", "distribution": [], "category_breakdown": [], "evaluation_metrics": None}
        frame = rows.reindex(columns=["description", "category"]).fillna({"description": "", "category": "other"})
        if frame.empty:
            predicted = []
        else:
            predicted = self.rf_model.predict(frame)
        distribution = []
        counts = Counter(map(str, predicted))
        total = len(predicted)
        for severity, label, color in [("Low", "Low Severity", "#10b981"), ("Medium", "Medium Severity", "#f59e0b"), ("High", "High Severity", "#ef4444")]:
            distribution.append({"severity": severity, "label": label, "count": counts[severity], "percentage": round(counts[severity] * 100 / total, 1) if total else 0.0, "color": color})
        breakdown = []
        for category, group in frame.assign(prediction=predicted).groupby("category") if len(frame) else []:
            grouped = Counter(map(str, group.prediction))
            breakdown.append({"category": category, "low": grouped["Low"], "medium": grouped["Medium"], "high": grouped["High"], "total": len(group)})
        return {"severity_status": "operational", "model_name": "Random Forest Severity Classifier", "total_evaluated": total, "distribution": distribution, "category_breakdown": breakdown, "evaluation_metrics": (self.rf_metrics or {}).get("evaluation_metrics", {}), "dataset_info": (self.rf_metrics or {}).get("dataset_info", {}), "disclaimer": "Synthetic-data Random Forest severity estimates are advisory only, not confirmed inspection findings."}

    def _state(self, name):
        meta = self.manifest.get("models", {}).get(name, {})
        if name not in self.models:
            return {"status": "unavailable", "model": "DecisionTreeClassifier", "message": meta.get("message", "No trained model is available. Export verified historical records and run train.py.")}
        metrics = meta.get("evaluation_metrics") or {}
        cross_validation_f1 = metrics.get("cross_validation_macro_f1")
        if cross_validation_f1 is not None and cross_validation_f1 < 0.60:
            return {"status": "unavailable", "model": "DecisionTreeClassifier", "metrics": metrics, "message": "Withheld by the quality gate: cross-validation macro F1 is below 0.60. Train with more verified historical data.", "dataset_info": meta.get("dataset_info", {})}
        return {"status": "operational", "model": "DecisionTreeClassifier", "metrics": metrics, "dataset_info": {**meta.get("dataset_info", {}), "demo_only": bool(self.manifest.get("dataset_info", {}).get("synthetic_data_used"))}}

    @staticmethod
    def _distribution(values, key):
        counts, total = Counter(map(str, values)), len(values)
        return [{key: label, "count": count, "percentage": round(count * 100 / total, 1) if total else 0} for label, count in sorted(counts.items())]

    @staticmethod
    def volume_forecast(rows):
        """Return a seven-day ARIMA forecast from dated complaint history.

        Forecasting is deliberately withheld when the history is too short or
        has no variation.  This keeps a flat, fabricated-looking forecast out
        of the officer dashboard.
        """
        if rows.empty or "createdAt" not in rows:
            return {"status": "unavailable", "message": "Forecast requires dated complaint history."}

        dates = pd.to_datetime(rows["createdAt"], errors="coerce", utc=True).dropna()
        if dates.empty:
            return {"status": "unavailable", "message": "Forecast requires valid complaint dates."}

        daily = dates.dt.normalize().value_counts().sort_index()
        latest_day = daily.index.max()
        earliest_day = max(daily.index.min(), latest_day - pd.Timedelta(days=FORECAST_HISTORY_DAYS - 1))
        history = daily.reindex(
            pd.date_range(earliest_day, latest_day, freq="D", tz="UTC"), fill_value=0
        ).astype(float)
        if len(history) < 14:
            return {"status": "unavailable", "message": "Forecast requires at least 14 days of dated history."}
        if history.nunique() < 2:
            return {"status": "unavailable", "message": "Forecast requires varying complaint-volume history."}

        try:
            # Limit optimizer iterations so an unstable data series cannot
            # make the officer Analytics endpoint time out.
            fitted = ARIMA(history, order=(1, 0, 1)).fit(method_kwargs={"maxiter": 50})
            projection = fitted.get_forecast(steps=7)
            predicted = projection.predicted_mean
            intervals = projection.conf_int(alpha=0.05)
            forecast = []
            for date, value in predicted.items():
                bounds = intervals.loc[date]
                forecast.append({
                    "date": date.date().isoformat(),
                    "predicted_count": max(0, round(float(value), 1)),
                    "lower_bound": max(0, round(float(bounds.iloc[0]), 1)),
                    "upper_bound": max(0, round(float(bounds.iloc[1]), 1)),
                })
            return {"status": "operational", "model": "ARIMA(1,0,1)", "history_days": len(history), "forecast": forecast}
        except Exception:
            # Do not expose internals from the analytics endpoint; the rest of
            # the dashboard remains available when a numerical fit fails.
            return {"status": "unavailable", "message": "Forecast could not be fitted to the available history."}

    def analytics(self, complaints):
        result = {"ml_status": "unavailable", "model_family": "DecisionTreeClassifier", "models": {name: self._state(name) for name in MODEL_FILES}}
        rows = pd.DataFrame(complaints)
        result.update(self.severity_analytics(rows))
        ready = []
        if result["models"]["status"]["status"] == "operational" and not rows.empty:
            open_rows = rows[~rows.get("status", pd.Series(index=rows.index, dtype=str)).isin(["resolved", "closed", "fake"])]
            if not open_rows.empty:
                prediction = self.models["status"].predict(open_rows.reindex(columns=["description", "category", "district"]).fillna(""))
                result["models"]["status"].update({"evaluated_open_complaints": len(open_rows), "predicted_distribution": self._distribution(prediction, "status")})
                ready.append("status")
        if result["models"]["type"]["status"] == "operational" and not rows.empty:
            prediction = self.models["type"].predict(rows.reindex(columns=["description", "district"]).fillna(""))
            result["models"]["type"].update({"evaluated_complaints": len(rows), "predicted_distribution": self._distribution(prediction, "category")})
            ready.append("type")
        if result["models"]["risk"]["status"] == "operational" and not rows.empty:
            dated = rows.copy(); dated["createdAt"] = pd.to_datetime(dated.get("createdAt"), errors="coerce", utc=True); dated = dated.dropna(subset=["createdAt"])
            if dated.empty: result["models"]["risk"].update({"status": "unavailable", "message": "Risk prediction requires dated complaint history."})
            else:
                now, predictions = dated.createdAt.max(), []
                for district, group in dated.groupby(dated.get("district", "Unassigned").fillna("Unassigned")):
                    recent30, recent7 = group[group.createdAt >= now - pd.Timedelta(days=30)], group[group.createdAt >= now - pd.Timedelta(days=7)]
                    x = pd.DataFrame([{ "district": str(district), "prior_30d_count": len(recent30), "prior_7d_count": len(recent7), "category_diversity": recent30.category.nunique() }])
                    predictions.append({"district": str(district), "risk": str(self.models["risk"].predict(x)[0])})
                result["models"]["risk"].update({"predicted_area_risk": predictions, "method": "Training labels use a following 30-day volume tertile; live features use only earlier windows."})
                ready.append("risk")
        result["volume_forecast"] = self.volume_forecast(rows)
        # The severity dashboard uses its own Random Forest artifact.  Its
        # availability must not be hidden merely because a separate Decision
        # Tree model is withheld by its quality gate.
        result["ml_status"] = "operational" if ready or result["severity_status"] == "operational" else "unavailable"
        result["message"] = (
            "At least one analytics model is available."
            if result["ml_status"] == "operational"
            else "ML predictions are unavailable: no suitable trained model is available."
        )
        return result

ml_service_instance = DecisionTreeAnalyticsService()
