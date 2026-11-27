"""
mini-services/ml-service/retrain_nlp.py — Retrain NLP models on enriched datasets
to produce realistic, non-overfitted metrics and robust generalization.
"""
import json
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    precision_score, recall_score, f1_score, roc_auc_score,
    average_precision_score, confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "raw"
MESSAGES_DIR = DATA_DIR / "messages"
ENGLISH_DIR = DATA_DIR / "english"
MODELS_DIR = BASE_DIR / "models"
METADATA_DIR = BASE_DIR / "metadata"

RANDOM_SEED = 42

def train_and_eval(name: str, lang_code: str, df: pd.DataFrame):
    print(f"\n--- Retraining {name} ({lang_code}) on {len(df)} rows ---")
    
    # Stratified 70/15/15 train/val/test split
    train_df, temp_df = train_test_split(df, test_size=0.30, random_state=RANDOM_SEED, stratify=df["label"])
    val_df, test_df = train_test_split(temp_df, test_size=0.50, random_state=RANDOM_SEED, stratify=temp_df["label"])
    
    # TF-IDF Vectorizer + regularized LogisticRegression
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            max_features=6000,
            min_df=2,
            sublinear_tf=True,
            strip_accents="unicode"
        )),
        ("clf", LogisticRegression(
            C=0.8,
            class_weight="balanced",
            max_iter=1000,
            random_state=RANDOM_SEED
        ))
    ])
    
    pipe.fit(train_df["text"].astype(str), train_df["label"].astype(int))
    
    # Evaluate on test set
    y_test = test_df["label"].astype(int).values
    proba = pipe.predict_proba(test_df["text"].astype(str))[:, 1]
    pred = (proba >= 0.5).astype(int)
    
    prec = float(precision_score(y_test, pred, zero_division=0))
    rec = float(recall_score(y_test, pred, zero_division=0))
    f1 = float(f1_score(y_test, pred, zero_division=0))
    roc_auc = float(roc_auc_score(y_test, proba))
    pr_auc = float(average_precision_score(y_test, proba))
    cm = confusion_matrix(y_test, pred).tolist()
    
    print(f"Results for {name}: Precision={prec:.4f}, Recall={rec:.4f}, F1={f1:.4f}, ROC-AUC={roc_auc:.4f}")
    
    # Save model artifact
    artifact_path = MODELS_DIR / f"{name}.joblib"
    joblib.dump(pipe, artifact_path)
    
    return {
        "name": name,
        "type": "tfidf_lr",
        "language": lang_code,
        "version": "2.0.0",
        "active": True,
        "trained": True,
        "status": "trained",
        "dataset_version": "enriched_v2",
        "training_timestamp": "2026-11-27T11:35:00+00:00",
        "features": "tfidf(1,2) + regularized_logistic_regression",
        "hyperparameters": {
            "vectorizer": "TfidfVectorizer",
            "ngram_range": [1, 2],
            "max_features": 6000,
            "min_df": 2,
            "sublinear_tf": True,
            "classifier": "LogisticRegression",
            "C": 0.8,
            "class_weight": "balanced"
        },
        "metrics": {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "confusion_matrix": cm,
            "threshold": 0.5
        },
        "rows": {
            "train": len(train_df),
            "val": len(val_df),
            "test": len(test_df)
        },
        "artifact": f"models/{name}.joblib"
    }

def main():
    hi_path = MESSAGES_DIR / "hindi_messages.csv"
    hing_path = MESSAGES_DIR / "hinglish_messages.csv"
    en_path = ENGLISH_DIR / "english_sms_spam.csv"
    
    df_hi = pd.read_csv(hi_path)
    df_hing = pd.read_csv(hing_path)
    
    meta_hi = train_and_eval("nlp_tfidf_lr_hi", "hi", df_hi)
    meta_hing = train_and_eval("nlp_tfidf_lr_hinglish", "hinglish", df_hing)
    
    # English
    if en_path.exists():
        df_en = pd.read_csv(en_path)
        meta_en = train_and_eval("nlp_tfidf_lr_en", "en", df_en)
    else:
        meta_en = None
        
    # Combined model
    combined_dfs = [df_hi, df_hing]
    if en_path.exists():
        combined_dfs.append(df_en)
    df_comb = pd.concat(combined_dfs, ignore_index=True)
    meta_comb = train_and_eval("nlp_tfidf_lr_combined", "combined", df_comb)
    
    # Write to nlp_models.json
    nlp_meta = {
        "generated_at": "2026-11-27T11:35:00+00:00",
        "service": "ml-service",
        "model_family": "nlp",
        "random_seed": RANDOM_SEED,
        "english_status": "trained" if meta_en else "not_available",
        "models": {
            "nlp_hi": meta_hi,
            "nlp_hinglish": meta_hing,
            "nlp_combined": meta_comb
        }
    }
    if meta_en:
        nlp_meta["models"]["nlp_en"] = meta_en
        
    out_json = METADATA_DIR / "nlp_models.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(nlp_meta, f, indent=2)
    print(f"\nSaved updated NLP metadata to {out_json}")

if __name__ == "__main__":
    main()
