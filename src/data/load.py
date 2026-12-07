"""Load and validate the UCI Diabetes 130-US Hospitals dataset."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MISSING_TOKENS = {"?", "NULL", "Unknown/Invalid", ""}


def load_diabetes_csv(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    df = pd.read_csv(path)
    df = df.replace(list(MISSING_TOKENS), np.nan)
    if "time_in_hospital" not in df.columns:
        raise ValueError("Expected outcome column time_in_hospital")
    return df


def load_ids_mapping(path: str | Path) -> dict[str, pd.DataFrame]:
    """Parse IDS_mapping.csv into keyed lookup tables."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    tables: dict[str, pd.DataFrame] = {}
    current_key: str | None = None
    rows: list[list[str]] = []

    def flush() -> None:
        nonlocal rows, current_key
        if current_key and rows:
            header = rows[0]
            body = rows[1:] if len(rows) > 1 else []
            tables[current_key] = pd.DataFrame(body, columns=header)
        rows = []

    for line in lines:
        if not line.strip():
            flush()
            current_key = None
            continue
        parts = line.split(",", 1)
        if len(parts) == 2 and parts[0] and parts[1] and not parts[0].startswith(" "):
            if current_key is None and "_" in parts[0]:
                flush()
                current_key = parts[0].strip()
                rows = [parts]
                continue
        if current_key:
            rows.append(line.split(",", 1) if "," in line else [line])
    flush()
    return tables


def dataset_summary(df: pd.DataFrame) -> dict[str, float | int]:
    los = df["time_in_hospital"]
    return {
        "n_encounters": len(df),
        "n_patients": int(df["patient_nbr"].nunique()),
        "los_min": int(los.min()),
        "los_max": int(los.max()),
        "los_mean": round(float(los.mean()), 2),
        "pct_los_ge_7": round(float((los >= 7).mean()) * 100, 1),
    }