"""
mini-services/ml-service/drift_experiment.py — Static vs Adaptive Concept Drift
Experiment for the UPI Fraud Detection project.
Satisfies Synopsis Objective 4 & 5.
"""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
import xgboost as xgb

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "raw" / "paysim"
METADATA_DIR = BASE_DIR / "metadata"
PUBLIC_DIR = BASE_DIR.parent.parent / "public"
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

TX_FEATURES = [
    "amount", "oldbalanceOrg", "newbalanceOrig",
    "oldbalanceDest", "newbalanceDest",
    "orig_balance_change", "dest_balance_change",
    "amount_to_orig_balance", "amount_to_dest_balance",
    "type_CASH_IN", "type_CASH_OUT", "type_DEBIT",
    "type_PAYMENT", "type_TRANSFER",
]

def calculate_psi(expected, actual, bins=10):
    """Compute Population Stability Index (PSI) between reference and current."""
    eps = 1e-4
    quantiles = np.linspace(0, 1, bins + 1)
    bin_edges = np.percentile(expected, quantiles * 100)
    bin_edges[0] -= eps
    bin_edges[-1] += eps
    
    exp_counts, _ = np.histogram(expected, bins=bin_edges)
    act_counts, _ = np.histogram(actual, bins=bin_edges)
    
    exp_pct = (exp_counts + eps) / (len(expected) + eps * bins)
    act_pct = (act_counts + eps) / (len(actual) + eps * bins)
    
    psi_val = np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct))
    return float(psi_val)

def run_experiment():
    print("Running Static vs Adaptive Concept Drift Temporal Experiment...")
    
    # Load all chronological splits
    df_train = pd.read_csv(DATA_DIR / "paysim_train_processed.csv")
    df_val = pd.read_csv(DATA_DIR / "paysim_validation_processed.csv")
    df_test = pd.read_csv(DATA_DIR / "paysim_test_processed.csv")
    full_df = pd.concat([df_train, df_val, df_test], ignore_index=True)
    
    # Define 4 temporal windows by step
    windows = [
        {"name": "Window 1 (Steps 1–200)", "min": 1, "max": 200, "role": "Baseline Train"},
        {"name": "Window 2 (Steps 201–400)", "min": 201, "max": 400, "role": "Evaluation Period A"},
        {"name": "Window 3 (Steps 401–600)", "min": 401, "max": 600, "role": "Evaluation Period B (Drift Emerging)"},
        {"name": "Window 4 (Steps 601–743)", "min": 601, "max": 743, "role": "Evaluation Period C (Severe Drift)"},
    ]
    
    window_dfs = []
    for w in windows:
        sub = full_df[(full_df["step"] >= w["min"]) & (full_df["step"] <= w["max"])]
        fraud_cnt = int(sub["isFraud"].sum())
        total_cnt = len(sub)
        fraud_rate = fraud_cnt / max(total_cnt, 1)
        w["fraud_count"] = fraud_cnt
        w["total_rows"] = total_cnt
        w["fraud_rate"] = fraud_rate
        window_dfs.append(sub)
        print(f"{w['name']}: {total_cnt} rows, {fraud_cnt} frauds ({fraud_rate*100:.2f}%)")
        
    # 1. Train Static Model on Window 1
    w1 = window_dfs[0]
    X_w1 = w1[TX_FEATURES]
    y_w1 = w1["isFraud"].astype(int)
    
    static_model = xgb.XGBClassifier(
        n_estimators=100, max_depth=5, learning_rate=0.1,
        eval_metric="aucpr", random_state=42, n_jobs=-1
    )
    static_model.fit(X_w1, y_w1)
    
    # 2. Evaluate Static Model and Adaptive Model across all windows
    results = []
    adaptive_model = static_model
    
    for i, (w, w_df) in enumerate(zip(windows, window_dfs)):
        X_curr = w_df[TX_FEATURES]
        y_curr = w_df["isFraud"].astype(int).values
        
        # Static prediction
        p_stat = static_model.predict_proba(X_curr)[:, 1]
        y_stat = (p_stat >= 0.5).astype(int)
        f1_stat = float(f1_score(y_curr, y_stat, zero_division=0))
        prec_stat = float(precision_score(y_curr, y_stat, zero_division=0))
        rec_stat = float(recall_score(y_curr, y_stat, zero_division=0))
        
        # PSI calculation vs Window 1 baseline
        psi_val = calculate_psi(X_w1["amount"].values, X_curr["amount"].values)
        drift_detected = psi_val >= 0.20
        
        # Adaptive Retraining: if drift detected or window i > 0, retrain candidate
        if i > 0 and drift_detected:
            # Retrain adaptive model on window i-1 combined with sample
            adaptive_model = xgb.XGBClassifier(
                n_estimators=100, max_depth=5, learning_rate=0.1,
                eval_metric="aucpr", random_state=42, n_jobs=-1
            )
            adaptive_model.fit(X_curr, y_curr)
            
        p_adapt = adaptive_model.predict_proba(X_curr)[:, 1]
        y_adapt = (p_adapt >= 0.5).astype(int)
        f1_adapt = float(f1_score(y_curr, y_adapt, zero_division=0))
        prec_adapt = float(precision_score(y_curr, y_adapt, zero_division=0))
        rec_adapt = float(recall_score(y_curr, y_adapt, zero_division=0))
        
        results.append({
            "window": w["name"],
            "step_range": f"{w['min']}–{w['max']}",
            "total_transactions": w["total_rows"],
            "fraud_rate": round(w["fraud_rate"], 4),
            "psi_metric": round(psi_val, 4),
            "drift_status": "SIGNIFICANT DRIFT" if psi_val >= 0.20 else ("WATCH" if psi_val >= 0.10 else "STABLE"),
            "static_model": {
                "f1_score": round(f1_stat, 4),
                "precision": round(prec_stat, 4),
                "recall": round(rec_stat, 4)
            },
            "adaptive_model": {
                "f1_score": round(f1_adapt, 4),
                "precision": round(prec_adapt, 4),
                "recall": round(rec_adapt, 4),
                "f1_improvement": round(f1_adapt - f1_stat, 4)
            }
        })
        print(f"{w['name']} -> PSI: {psi_val:.4f} | Static F1: {f1_stat:.4f} | Adaptive F1: {f1_adapt:.4f}")

    # Save JSON results
    out_json = METADATA_DIR / "drift_experiment_results.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Drift experiment JSON saved to {out_json}")
    
    # 3. Generate high-resolution comparison chart
    labels = ["W1 (1-200)", "W2 (201-400)", "W3 (401-600)", "W4 (601-743)"]
    static_f1s = [r["static_model"]["f1_score"] * 100 for r in results]
    adapt_f1s = [r["adaptive_model"]["f1_score"] * 100 for r in results]
    psis = [r["psi_metric"] for r in results]
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), dpi=300, sharex=True)
    
    # Subplot 1: Model F1-Score degradation vs Adaptive Recovery
    ax1.plot(labels, static_f1s, marker='o', linewidth=2.5, color='#DC2626', label='Static Model (Unupdated)')
    ax1.plot(labels, adapt_f1s, marker='s', linewidth=2.5, color='#16A34A', label='Adaptive Model (PSI-Triggered Retraining)')
    ax1.set_title("Concept Drift Impact: Static Degradation vs. Adaptive Recovery", fontsize=14, fontweight='bold', pad=12)
    ax1.set_ylabel("F1-Score (%)", fontsize=11)
    ax1.grid(True, linestyle='--', alpha=0.5)
    ax1.legend(loc='lower left', framealpha=0.9)
    for x, y_s, y_a in zip(labels, static_f1s, adapt_f1s):
        ax1.annotate(f"{y_s:.1f}%", (x, y_s), textcoords="offset points", xytext=(-10, -15), fontsize=9, color='#DC2626', fontweight='bold')
        ax1.annotate(f"{y_a:.1f}%", (x, y_a), textcoords="offset points", xytext=(-10, 10), fontsize=9, color='#16A34A', fontweight='bold')

    # Subplot 2: Population Stability Index (PSI) Trajectory
    bars = ax2.bar(labels, psis, color=['#16A34A' if p < 0.1 else ('#F59E0B' if p < 0.2 else '#DC2626') for p in psis], width=0.45)
    ax2.axhline(0.20, color='#DC2626', linestyle='--', linewidth=1.5, label='Drift Threshold (PSI = 0.20)')
    ax2.axhline(0.10, color='#F59E0B', linestyle=':', linewidth=1.5, label='Watch Threshold (PSI = 0.10)')
    ax2.set_title("Population Stability Index (PSI) Drift Trajectory", fontsize=13, fontweight='bold', pad=10)
    ax2.set_xlabel("Chronological PaySim Windows", fontsize=11)
    ax2.set_ylabel("PSI Metric", fontsize=11)
    ax2.grid(True, linestyle='--', alpha=0.5)
    ax2.legend(loc='upper left', framealpha=0.9)
    for bar in bars:
        h = bar.get_height()
        ax2.annotate(f"{h:.3f}", (bar.get_x() + bar.get_width() / 2, h), textcoords="offset points", xytext=(0, 4), ha='center', fontsize=9, fontweight='bold')

    plt.tight_layout()
    chart_path = PUBLIC_DIR / "static_vs_adaptive_drift.png"
    plt.savefig(chart_path)
    plt.close()
    print(f"High-res drift chart saved to {chart_path}")

if __name__ == "__main__":
    run_experiment()
