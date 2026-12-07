"""Patient-grouped train/test splits and cross-validation."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit


def patient_train_test_split(
    df: pd.DataFrame,
    patient_col: str = "patient_nbr",
    test_size: float = 0.2,
    random_state: int = 625,
) -> tuple[pd.Index, pd.Index]:
    gss = GroupShuffleSplit(
        n_splits=1, test_size=test_size, random_state=random_state
    )
    groups = df[patient_col].values
    (train_idx, test_idx) = next(gss.split(df, groups=groups))
    return df.index[train_idx], df.index[test_idx]


def patient_kfold(
    df: pd.DataFrame, n_splits: int = 5, patient_col: str = "patient_nbr"
) -> GroupKFold:
    return GroupKFold(n_splits=n_splits)


def benchmark_sample_sizes(
    n_full: int, sizes: list[int] | None = None
) -> list[int]:
    if sizes is None:
        sizes = [1000, 5000, 10000, 25000, 50000]
    return [s for s in sizes if s <= n_full]