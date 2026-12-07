"""Evaluation metrics for count regression."""

from __future__ import annotations

import numpy as np

from src.models.l1_poisson import poisson_deviance


def mean_absolute_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))


def evaluate_regression(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "mae": mean_absolute_error(y_true, y_pred),
        "poisson_deviance": poisson_deviance(y_true, y_pred),
    }