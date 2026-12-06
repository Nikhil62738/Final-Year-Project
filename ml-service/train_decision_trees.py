"""Train the three Analytics-only Decision Tree models from a verified CSV export.

Required columns: description, category, district, status, createdAt.  Status
training deliberately uses only final verified outcomes (resolved/closed/fake).
No bundled synthetic dataset is used by this command.
"""
import json, os, sys
import joblib, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

BASE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(BASE, "model")
CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "data", "verified_complaints.csv")

def metric(pipe, x, y):
    xt, xv, yt, yv = train_test_split(x, y, test_size=.2, random_state=42, stratify=y)
    pipe.fit(xt, yt); p = pipe.predict(xv); labels = sorted(y.unique())
    precision, recall, f1, _ = precision_recall_fscore_support(yv, p, average="macro", zero_division=0)
    folds = min(5, int(y.value_counts().min()))
    return pipe, {"macro_precision": round(float(precision),4), "macro_recall": round(float(recall),4), "macro_f1": round(float(f1),4), "confusion_matrix": {"labels": labels, "matrix": confusion_matrix(yv,p,labels=labels).tolist()}, "cross_validation_macro_f1": round(float(cross_val_score(pipe, x, y, cv=folds, scoring="f1_macro").mean()),4) if folds >= 2 else None}

def text_categorical(text, categorical):
    return ColumnTransformer([("text", TfidfVectorizer(max_features=1500, ngram_range=(1,2), stop_words="english"), text), ("cat", OneHotEncoder(handle_unknown="ignore"), categorical)])

def build_risk_rows(df):
    df = df.copy(); df.createdAt = pd.to_datetime(df.createdAt, errors="coerce", utc=True); df = df.dropna(subset=["createdAt"])
    rows = []
    for cutoff in pd.date_range(df.createdAt.min().normalize()+pd.Timedelta(days=30), df.createdAt.max().normalize()-pd.Timedelta(days=30), freq="7D", tz="UTC"):
        for district in df.district.dropna().unique():
            g = df[df.district == district]; prior30 = g[(g.createdAt < cutoff) & (g.createdAt >= cutoff-pd.Timedelta(days=30))]; prior7 = g[(g.createdAt < cutoff) & (g.createdAt >= cutoff-pd.Timedelta(days=7))]
            future = g[(g.createdAt >= cutoff) & (g.createdAt < cutoff+pd.Timedelta(days=30))]
            rows.append({"district":district,"prior_30d_count":len(prior30),"prior_7d_count":len(prior7),"category_diversity":prior30.category.nunique(),"future_count":len(future)})
    risk = pd.DataFrame(rows)
    if len(risk): risk["risk"] = pd.qcut(risk.future_count.rank(method="first"), 3, labels=["Low","Medium","High"])
    return risk

def main():
    os.makedirs(OUT, exist_ok=True)
    is_synthetic = "demo_synthetic" in os.path.basename(CSV)
    manifest = {"model_family":"DecisionTreeClassifier", "dataset_info":{"source": os.path.abspath(CSV), "synthetic_data_used":is_synthetic, "limitation_note":"Synthetic development demonstration only; metrics are not real-world performance." if is_synthetic else "Trained from supplied historical export."}, "models":{}}
    if not os.path.exists(CSV):
        for name in ("status","type","risk"): manifest["models"][name] = {"message":"Unavailable: verified_complaints.csv was not supplied."}
        json.dump(manifest, open(os.path.join(OUT,"decision_tree_metrics.json"),"w"), indent=2); return
    df = pd.read_csv(CSV); required={"description","category","district","status","createdAt"}
    if not required.issubset(df): raise ValueError("CSV must contain: " + ", ".join(sorted(required)))
    df = df.fillna({"description":"","category":"other","district":"Unassigned","status":""})
    specs = [("status", df[df.status.isin(["resolved","closed","fake"])], ["description","category","district"], "status", text_categorical("description",["category","district"])), ("type", df, ["description","district"], "category", text_categorical("description",["district"]))]
    for name, data, columns, target, prep in specs:
        counts=data[target].value_counts()
        if len(data) < 30 or len(counts)<2 or counts.min()<2: manifest["models"][name]={"message":"Unavailable: insufficient verified labeled records (need at least 30 records, 2 per class)."}; continue
        model, metrics = metric(Pipeline([("preprocess",prep),("tree",DecisionTreeClassifier(max_depth=12,min_samples_leaf=3,random_state=42,class_weight="balanced"))]), data[columns], data[target])
        joblib.dump(model, os.path.join(OUT, name+"_decision_tree.joblib")); manifest["models"][name]={"evaluation_metrics":metrics,"dataset_info":{"records":len(data),"label":target,"test_split":"80/20 stratified random_state=42"}}
    risk=build_risk_rows(df)
    if len(risk)>=30 and risk.risk.value_counts().min()>=2:
        model,metrics=metric(Pipeline([("preprocess",ColumnTransformer([("district",OneHotEncoder(handle_unknown="ignore"),["district"]),("numeric","passthrough",["prior_30d_count","prior_7d_count","category_diversity"])])),("tree",DecisionTreeClassifier(max_depth=6,min_samples_leaf=3,random_state=42,class_weight="balanced"))]),risk[["district","prior_30d_count","prior_7d_count","category_diversity"]],risk.risk)
        joblib.dump(model,os.path.join(OUT,"risk_decision_tree.joblib")); manifest["models"]["risk"]={"evaluation_metrics":metrics,"dataset_info":{"records":len(risk),"label":"following 30-day complaint-volume tertile","leakage_control":"Features contain only complaint history before each cutoff."}}
    else: manifest["models"]["risk"]={"message":"Unavailable: insufficient dated historical area windows."}
    json.dump(manifest,open(os.path.join(OUT,"decision_tree_metrics.json"),"w"),indent=2)
if __name__ == "__main__": main()
