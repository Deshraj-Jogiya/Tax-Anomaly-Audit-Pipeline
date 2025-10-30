"""Where should the model's risk-score flag line sit? Scores the ledger with the same Benford and Isolation Forest steps as
audit_detection.py (without writing to the database), then for thresholds 40 to 80 counts the model-only flags, their precision and
recall against the injected anomalies, and the anomalies the model adds on top of the tax-rate rule. Writes
exports/model_threshold_sweep.csv."""
import os
import sqlite3
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "models"))
from audit_detection import calculate_benford_scores, load_data, run_isolation_forest  # noqa: E402
from etl.validate import validate  # noqa: E402

DB = os.path.join(ROOT, "data", "tax_compliance.db")
OUT = os.path.join(ROOT, "exports", "model_threshold_sweep.csv")
THRESHOLDS = [40, 45, 50, 55, 60, 65, 70, 75, 80]


def scored(db_path=DB):
    df = run_isolation_forest(calculate_benford_scores(load_data(db_path)))
    df["compliance_risk_score"] = (0.30 * df["benford_dev_score"] + 0.70 * df["iforest_score"]) * 100
    df["rule_flag"] = validate(df)["tax_rate_mismatch"].astype(bool)
    with sqlite3.connect(db_path) as conn:
        labels = {r[0] for r in conn.execute("SELECT entry_id FROM injected_anomalies")}
    df["truth"] = df["entry_id"].isin(labels)
    return df


def sweep(df, thresholds=THRESHOLDS):
    rows, truth = [], df["truth"]
    for t in thresholds:
        model = df["compliance_risk_score"] >= t
        tp = int((model & truth).sum())
        rows.append({"threshold": t, "model_flagged": int(model.sum()), "model_correct": tp,
                     "precision": round(tp / model.sum(), 4) if model.any() else None,
                     "recall": round(tp / truth.sum(), 4),
                     "adds_beyond_rule": int((model & truth & ~df["rule_flag"]).sum()),
                     "false_alarms_beyond_rule": int((model & ~truth & ~df["rule_flag"]).sum())})
    return pd.DataFrame(rows)


def main():
    table = sweep(scored())
    table.to_csv(OUT, index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
