"""
End-to-end pipeline: train models on admission vs full feature sets, export JSON for website.

Usage (from project root):
    python -m scripts.run_pipeline
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data.features import add_diagnosis_chapters, build_preprocessor, feature_columns
from src.data.load import dataset_summary, load_diabetes_csv
from src.evaluation.metrics import evaluate_regression, mean_absolute_error
from src.evaluation.split import patient_train_test_split
from src.models.l1_poisson import L1PoissonRegression

ALPHA_GRID = [1e-5, 1e-4, 1e-3, 1e-2, 0.05]


def _tune_l1_alpha(X, y, groups, max_iter: int = 200) -> float:
    gkf = GroupKFold(n_splits=3)
    best_alpha = ALPHA_GRID[0]
    best_mae = float("inf")
    for alpha in ALPHA_GRID:
        maes = []
        for tr, va in gkf.split(X, y, groups):
            model = L1PoissonRegression(alpha=alpha, max_iter=max_iter, tol=1e-5)
            model.fit(X[tr, :], y[tr])
            pred = model.predict(X[va, :])
            maes.append(mean_absolute_error(y[va], pred))
        m = float(np.mean(maes))
        if m < best_mae:
            best_mae = m
            best_alpha = alpha
    return best_alpha


def main() -> None:
    data_path = ROOT / "diabetic_data.csv"
    df = load_diabetes_csv(data_path)
    df = add_diagnosis_chapters(df)

    los_counts = (
        df["time_in_hospital"].value_counts().sort_index().astype(int).to_dict()
    )
    summary = dataset_summary(df)

    y_col = "time_in_hospital"
    train_idx, test_idx = patient_train_test_split(df)
    train_df = df.loc[train_idx]
    test_df = df.loc[test_idx]
    groups_train = train_df["patient_nbr"].values

    results: dict = {
        "summary": summary,
        "los_histogram": {str(k): v for k, v in los_counts.items()},
        "method_notes": (
            "20% patient hold-out; 3-fold GroupKFold for L1 alpha; "
            "preprocessing fit on training encounters only."
        ),
        "feature_sets": {},
    }

    for feature_set in ("admission", "full"):
        cols = feature_columns(feature_set)
        prep = build_preprocessor(cols)
        X_train = prep.fit_transform(train_df[cols])
        X_test = prep.transform(test_df[cols])
        y_train = train_df[y_col].values.astype(float)
        y_test = test_df[y_col].values.astype(float)

        if hasattr(X_train, "tocsr"):
            X_train_m = X_train.tocsr()
            X_test_m = X_test.tocsr()
        else:
            X_train_m = X_train
            X_test_m = X_test

        row: dict = {"models": {}}

        baseline = DummyRegressor(strategy="mean")
        baseline.fit(np.zeros((len(y_train), 1)), y_train)
        pred_base = baseline.predict(np.zeros((len(y_test), 1)))
        row["models"]["mean_baseline"] = evaluate_regression(y_test, pred_base)

        t0 = time.perf_counter()
        best_alpha = _tune_l1_alpha(X_train_m, y_train, groups_train)
        l1 = L1PoissonRegression(alpha=best_alpha, max_iter=400, tol=1e-5)
        fit_l1 = l1.fit(X_train_m, y_train)
        pred_l1 = l1.predict(X_test_m)
        row["models"]["l1_poisson_custom"] = {
            **evaluate_regression(y_test, pred_l1),
            "alpha": best_alpha,
            "n_iter": fit_l1.n_iter_,
            "fit_time_s": round(fit_l1.fit_time_s_, 3),
            "n_nonzero_coef": int(np.sum(np.abs(l1.coef_) > 1e-8)),
        }

        skl = PoissonRegressor(alpha=best_alpha, max_iter=500)
        t1 = time.perf_counter()
        skl.fit(X_train_m, y_train)
        pred_skl = skl.predict(X_test_m)
        row["models"]["poisson_sklearn"] = {
            **evaluate_regression(y_test, pred_skl),
            "alpha": best_alpha,
            "fit_time_s": round(time.perf_counter() - t1, 3),
        }

        rf = RandomForestRegressor(
            n_estimators=120,
            max_depth=14,
            min_samples_leaf=40,
            random_state=625,
            n_jobs=-1,
        )
        t2 = time.perf_counter()
        rf.fit(X_train_m, y_train)
        pred_rf = rf.predict(X_test_m)
        row["models"]["random_forest"] = {
            **evaluate_regression(y_test, pred_rf),
            "fit_time_s": round(time.perf_counter() - t2, 3),
        }

        row["leakage_gap_mae_vs_admission_rf"] = None
        results["feature_sets"][feature_set] = row

    adm_mae = results["feature_sets"]["admission"]["models"]["random_forest"]["mae"]
    full_mae = results["feature_sets"]["full"]["models"]["random_forest"]["mae"]
    results["feature_sets"]["full"]["leakage_gap_mae_vs_admission_rf"] = round(
        adm_mae - full_mae, 3
    )

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out_dir / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    web_data = ROOT / "website" / "data"
    web_data.mkdir(parents=True, exist_ok=True)
    (web_data / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(json.dumps(results, indent=2))
    print(f"\nWrote {out_dir / 'results.json'} and website/data/results.json")


if __name__ == "__main__":
    main()