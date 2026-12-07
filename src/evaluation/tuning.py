"""Lightweight patient-grouped hyperparameter search."""

from __future__ import annotations

from typing import Callable

import numpy as np
from sklearn.model_selection import GroupKFold

from src.evaluation.metrics import mean_absolute_error


def grouped_mae_cv(
    X,
    y: np.ndarray,
    groups: np.ndarray,
    fit_predict_fn: Callable[[object, np.ndarray, np.ndarray, object], np.ndarray],
    param_grid: list[object],
    n_splits: int = 3,
) -> tuple[object, float]:
    """
    Return the param value with lowest mean CV MAE.
    fit_predict_fn(param, X_train, y_train, X_val) -> y_pred on val.
    """
    gkf = GroupKFold(n_splits=n_splits)
    best_param = param_grid[0]
    best_score = float("inf")

    for param in param_grid:
        scores: list[float] = []
        for train_ix, val_ix in gkf.split(X, y, groups):
            pred = fit_predict_fn(param, X, y, (train_ix, val_ix))
            scores.append(mean_absolute_error(y[val_ix], pred))
        mean_score = float(np.mean(scores))
        if mean_score < best_score:
            best_score = mean_score
            best_param = param
    return best_param, best_score