"""Feature engineering: admission vs full-encounter feature sets."""

from __future__ import annotations

from typing import Iterable

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ADMISSION_COLS = [
    "race",
    "gender",
    "age",
    "weight",
    "admission_type_id",
    "discharge_disposition_id",
    "admission_source_id",
    "payer_code",
    "medical_specialty",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "diag_1",
    "diag_2",
    "diag_3",
    "number_diagnoses",
]

FULL_ENCOUNTER_EXTRA = [
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
    "max_glu_serum",
    "A1Cresult",
    "change",
    "diabetesMed",
]

CATEGORICAL = {
    "race",
    "gender",
    "age",
    "weight",
    "payer_code",
    "medical_specialty",
    "diag_1",
    "diag_2",
    "diag_3",
    "max_glu_serum",
    "A1Cresult",
    "change",
    "diabetesMed",
}

NUMERIC = {
    "admission_type_id",
    "discharge_disposition_id",
    "admission_source_id",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "number_diagnoses",
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
}


def icd_chapter(code: str | float | None) -> str:
    """Group ICD-9 style diagnosis codes into coarse clinical chapters."""
    if code is None or (isinstance(code, float) and pd.isna(code)):
        return "missing"
    s = str(code).strip()
    if not s or s.lower() in {"nan", "none"}:
        return "missing"
    if s.startswith("V"):
        return "supplementary_factors"
    if s.startswith("E"):
        return "external_causes"
    if s[0].isdigit():
        prefix = s.split(".")[0]
        try:
            n = int(prefix)
        except ValueError:
            return "other"
        if 1 <= n <= 139:
            return "infectious_parasitic"
        if 140 <= n <= 239:
            return "neoplasms"
        if 240 <= n <= 279:
            return "endocrine_metabolic"
        if 280 <= n <= 289:
            return "blood_immune"
        if 290 <= n <= 319:
            return "mental_disorders"
        if 320 <= n <= 389:
            return "nervous_sense"
        if 390 <= n <= 459:
            return "circulatory"
        if 460 <= n <= 519:
            return "respiratory"
        if 520 <= n <= 579:
            return "digestive"
        if 580 <= n <= 629:
            return "genitourinary"
        if 630 <= n <= 679:
            return "pregnancy"
        if 680 <= n <= 709:
            return "skin"
        if 710 <= n <= 739:
            return "musculoskeletal"
        if 740 <= n <= 759:
            return "congenital"
        if 760 <= n <= 799:
            return "perinatal_other"
        if 800 <= n <= 999:
            return "injury_poisoning"
    return "other"


def add_diagnosis_chapters(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("diag_1", "diag_2", "diag_3"):
        if col in out.columns:
            out[f"{col}_chapter"] = out[col].map(icd_chapter)
    return out


def feature_columns(feature_set: str) -> list[str]:
    if feature_set == "admission":
        base = ADMISSION_COLS.copy()
        return base + [f"{c}_chapter" for c in ("diag_1", "diag_2", "diag_3")]
    if feature_set == "full":
        cols = ADMISSION_COLS + FULL_ENCOUNTER_EXTRA
        return cols + [f"{c}_chapter" for c in ("diag_1", "diag_2", "diag_3")]
    raise ValueError(f"Unknown feature_set: {feature_set}")


def build_preprocessor(columns: Iterable[str]) -> ColumnTransformer:
    cols = list(columns)
    cat = [c for c in cols if c in CATEGORICAL or c.endswith("_chapter")]
    num = [c for c in cols if c in NUMERIC]

    return ColumnTransformer(
        transformers=[
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "onehot",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=True),
                        ),
                    ]
                ),
                cat,
            ),
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median"))]),
                num,
            ),
        ],
        remainder="drop",
        sparse_threshold=0.3,
    )