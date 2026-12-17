# BIOSTAT 625 Final Project: Predicting Hospital Length of Stay in Patients with Diabetes

**Aayush Sheth and Lizi Yang | University of Michigan**

## Final submission — start here

The final, revised analysis was merged into the main branch in [PR #1](https://github.com/acsheth/BIOSTAT-625-Final-Project/pull/1). The files in `lizi_revision/` are the authoritative version for grading and reproduction.

- **[Final report (PDF)](lizi_revision/report/final_report.pdf)**
- [Report source (R Markdown)](lizi_revision/report/final_report.Rmd)
- [Reproduction instructions and revised project documentation](lizi_revision/README.md)
- [Model performance results](lizi_revision/outputs/model_metrics.csv)
- [Revised analysis and supporting files](lizi_revision/)

The final project compares prediction accuracy and computational efficiency across feature-availability settings, with patient-grouped validation, a custom sparse L1-regularized Poisson solver, library benchmarks, and a median baseline. Full-encounter predictors are included to illustrate information leakage, not as a deployable admission-time model.

The original implementation, proposal, outputs, report template, slides, and website are retained as development history. The top-level `src/`, `scripts/`, `config/`, `outputs/`, `report/`, `slides/`, and `website/` directories reflect the earlier analysis; their numbers and reproduction commands should not be used in place of the final report or revised workflow.

---

<details>
<summary>Earlier project brief (archived draft; superseded by the final submission above)</summary>

# BIOSTAT 625 Final Report — Master Brief (for report writing)

> **Use this file with ChatGPT:** Ask it to write a **≤ 5 page** final report (R Markdown → PDF per syllabus) using the sections below. Include **ggplot2** figure descriptions (LOS histogram, MAE bar chart). Add **author contributions** and **generative AI disclosure** at the end.

---

## Project identification

| Field | Value |
|--------|--------|
| **Title** | Predicting Hospital Length of Stay in Patients with Diabetes: Model Performance, Computational Efficiency, and Information Leakage |
| **Authors** | Aayush Sheth, Lizi Yang |
| **Course** | BIOSTAT 625 |
| **Instructor** | Professor Hui Jiang |
| **Institution** | University of Michigan |
| **GitHub** | https://github.com/acsheth/BIOSTAT-625-Final-Project |

---

## Abstract (draft, ~150 words)

We predict hospital length of stay (LOS) for patients with diabetes using the UCI **Diabetes 130-US Hospitals (1999–2008)** cohort. The study compares **admission-time** predictors with a **full-encounter** feature set to assess **information leakage** when in-hospital labs, procedures, and medications are included. Models include a mean baseline, a custom **L1-regularized Poisson** regression (proximal gradient descent on sparse design matrices), sklearn’s `PoissonRegressor`, and random forest. Validation uses an 80/20 **patient-level** hold-out and 3-fold **GroupKFold** for penalty tuning. On held-out patients, random forest MAE was **2.00 days** (admission features) vs **1.68 days** (full encounter), a **0.32-day** gap illustrating leakage-driven optimism. Custom L1 Poisson achieved admission MAE **2.17 days**. Limitations include a historical cohort, LOS capped at 14 days, and uncertain timing of some clinical variables.

---

## Introduction & motivation

- LOS forecasting supports beds, staffing, and discharge planning.
- Patients with diabetes often have complex, resource-intensive stays.
- Models that use information collected **during** hospitalization can look accurate but are **not valid at admission**.
- **Central idea:** fit the same algorithms on two feature timelines and compare error on the same held-out patients.

### Research questions

1. How does adding **in-hospital** information change LOS prediction performance?
2. How do **regularized Poisson regression** (custom L1) and **random forest** compare in accuracy and **computational efficiency**?
3. Which patient, utilization, and clinical features matter most? (LASSO coefficients / RF importance — primary analysis in code; interpret briefly in discussion.)

---

## Data source & cohort

- **Source:** [UCI ML Repository — Dataset 296](https://archive.ics.uci.edu/dataset/296/diabetes) — *Diabetes 130-US Hospitals for Years 1999–2008*.
- **Unit:** one row = one hospital **encounter**; multiple encounters per patient possible.
- **Download locally:** `diabetic_data.csv`, `IDS_mapping.csv` (not redistributed on GitHub per course policy).

### Cohort summary (from latest pipeline)

| Statistic | Value |
|-----------|--------|
| Encounters | 101,766 |
| Unique patients | 71,518 |
| Outcome | `time_in_hospital` (days) |
| LOS range | 1–14 (inclusion criterion in extract) |
| Mean LOS | 4.4 days |
| Prolonged stay (LOS ≥ 7) | 20.8% |
| Most frequent LOS | **3 days** (17,756 encounters) |

### Outcome

- **`time_in_hospital`:** whole days in hospital; prediction error reported as **MAE in days**.

### Predictors (high level)

- Demographics: `race`, `gender`, `age`, `weight`
- Admission: `admission_type_id`, `admission_source_id`, `discharge_disposition_id`, `payer_code`, `medical_specialty`
- Prior utilization: `number_outpatient`, `number_emergency`, `number_inpatient`
- Diagnoses: `diag_1`, `diag_2`, `diag_3`, `number_diagnoses` → mapped to **ICD-9 chapters**
- In-hospital (full set): `num_lab_procedures`, `num_procedures`, `num_medications`, `max_glu_serum`, `A1Cresult`, `change`, `diabetesMed`

**Timing caveat (state in report):** discharge disposition and diagnosis timing are not timestamped in UCI; proposal treated some fields as “timing unclear.”

---

## Methods

### Feature sets

**A. Admission (prospective target)**  
`race`, `gender`, `age`, `weight`, `admission_type_id`, `discharge_disposition_id`, `admission_source_id`, `payer_code`, `medical_specialty`, prior utilization counts, `diag_1–3` + **chapter** features.

**B. Full encounter (leakage comparison)**  
All admission features **plus** lab/procedure/medication counts and glucose/A1c/treatment-change fields (`config/project.yaml`).

### Preprocessing

- Missing tokens (`?`, `NULL`, etc.) → `NaN`; median/mode imputation; one-hot encoding with **sparse** matrices for categoricals.
- ICD-9 codes grouped into clinical chapters (`src/data/features.py`).

### Validation design

- **80/20 split by `patient_nbr`** — no patient in both train and test.
- **3-fold GroupKFold** on training patients to select L1 penalty α ∈ {1e-5, 1e-4, 1e-3, 1e-2, 0.05}.
- Preprocessing **fit on training data only** (per fold for tuning).

### Models

| Model | Role |
|--------|------|
| Mean baseline | Predict training mean LOS |
| **L1 Poisson (custom)** | Course computational contribution — `src/models/l1_poisson.py` |
| `PoissonRegressor` (sklearn) | Package benchmark (default **L2**; same α as tuned for L1 grid) |
| Random forest | Nonlinear benchmark (`n_estimators=120`, `max_depth=14`) |

### Metrics

- **MAE** (mean absolute error, days)
- **Mean Poisson deviance** (lower is better)

### Computational contribution (custom L1 Poisson)

- Objective: mean Poisson negative log-likelihood + **α‖β‖₁** (aligned with sklearn scaling).
- **Proximal gradient descent:** gradient step on smooth loss + **soft-threshold** on coefficients.
- **Sparse CSR** matrix–vector products for high-dimensional one-hot features.
- Intercept refit each iteration; step size from dominant curvature heuristic.

---

## Results (latest run — use these numbers in tables)

**Method notes:** 20% patient hold-out; 3-fold GroupKFold for α; tuned **α = 1e-5**.

### Admission features

| Model | MAE (days) | Poisson deviance | Extra |
|--------|------------|------------------|--------|
| Mean baseline | 2.34 | 1.85 | — |
| L1 Poisson (custom) | 2.17 | 1.62 | 2227 nonzero coefs; ~6.0 s fit |
| Poisson (sklearn) | 1.98 | 1.40 | ~6.6 s fit |
| Random forest | 2.00 | 1.41 | ~22 s fit |

### Full encounter features

| Model | MAE (days) | Poisson deviance | Extra |
|--------|------------|------------------|--------|
| Mean baseline | 2.34 | 1.85 | — |
| L1 Poisson (custom) | 1.93 | 1.35 | 2177 nonzero coefs; ~7.2 s fit |
| Poisson (sklearn) | 1.70 | 1.06 | ~4.6 s fit |
| Random forest | **1.68** | **1.04** | ~141 s fit |

### Information leakage (random forest)

- Admission RF MAE: **2.00** → Full RF MAE: **1.68**
- **Gap: 0.32 days** on the same held-out patients (full minus admission improvement in MAE terms: admission − full = **0.32**).

### Interpretation (include in discussion)

- Mean baseline ~2.3 days MAE is plausible (outcome 1–14, mean ~4.4).
- Admission models improve **modestly** — many drivers unobserved at admission.
- Full-encounter models improve more — partly **leakage**, not deployable foresight.
- sklearn Poisson sometimes shows **convergence warnings** at 500 iterations; metrics still exported.

---

## Discussion, limitations, conclusions

**Conclusions**

- Parallel feature timelines quantify how much accuracy may come from post-admission information.
- Patient-grouped splits are required when encounters cluster by patient.
- Custom L1 Poisson meets the computational-learning goal; sklearn Poisson and RF provide benchmarks.

**Limitations**

- Historical data (1999–2008); generalizability limited.
- LOS **censored at 14 days**.
- No within-stay timestamps; admission vs in-hospital timing uncertain for some fields.
- Missingness in `weight`, `medical_specialty`, etc.

**Future work (optional sentence)**

- XGBoost, runtime vs sample size, prolonged LOS (≥7 d) classification, coefficient/importance plots.

---

## Author contributions (fill in before submission)

| Member | Contribution |
|--------|----------------|
| Aayush Sheth | _[e.g., L1 Poisson implementation, pipeline, GitHub, report]_ |
| Lizi Yang | _[e.g., proposal, EDA, sklearn/RF experiments, slides, report]_ |

---

## Generative AI disclosure (fill in before submission)

- **Tools:** _[e.g., ChatGPT, Cursor]_  
- **Use:** _[e.g., report drafting, code assistance, README]_  
- **Verification:** Results reproduced via `python -m scripts.run_pipeline` → `outputs/results.json`; authors reviewed code and methods.

---

## References (suggested)

1. UCI Machine Learning Repository. Diabetes 130-US Hospitals for Years 1999–2008. Dataset 296. https://archive.ics.uci.edu/dataset/296/diabetes  
2. Strack et al. (2014). *BioMed Research International* — associated publication for the diabetes hospital dataset.  
3. Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR* 12:2825–2830.

---

## Code: reproduce everything

### Setup

```bash
cd "Final Project - Final"
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### Run analysis (writes `outputs/results.json`)

```bash
python -m scripts.run_pipeline
```

### Load data in Python

```python
from src.data.load import load_diabetes_csv, dataset_summary
from src.data.features import add_diagnosis_chapters

df = load_diabetes_csv("diabetic_data.csv")
df = add_diagnosis_chapters(df)
print(dataset_summary(df))
```

### Patient-level train/test split

```python
from src.evaluation.split import patient_train_test_split

train_idx, test_idx = patient_train_test_split(df, test_size=0.2, random_state=625)
train_df = df.loc[train_idx]
test_df = df.loc[test_idx]
```

### Core algorithm: soft-threshold (L1 proximal step)

```python
import numpy as np

def soft_threshold(z, t):
    return np.sign(z) * np.maximum(np.abs(z) - t, 0.0)
```

### Fit custom L1 Poisson (after preprocessing)

```python
from src.models.l1_poisson import L1PoissonRegression

model = L1PoissonRegression(alpha=1e-5, max_iter=400, tol=1e-5)
model.fit(X_train_sparse, y_train)
pred = model.predict(X_test_sparse)
```

### Pipeline entry point (simplified)

```python
# scripts/run_pipeline.py — main steps:
# 1. load_diabetes_csv + add_diagnosis_chapters
# 2. patient_train_test_split
# 3. for feature_set in ("admission", "full"):
#      build_preprocessor → sparse X_train, X_test
#      tune alpha with GroupKFold → L1PoissonRegression
#      PoissonRegressor, RandomForestRegressor
#      evaluate MAE & deviance → outputs/results.json
```

---

## Repository layout

| Path | Purpose |
|------|---------|
| `scripts/run_pipeline.py` | End-to-end training & JSON export |
| `src/models/l1_poisson.py` | Custom L1 Poisson solver |
| `src/data/load.py`, `features.py` | Data load, ICD chapters, feature sets |
| `src/evaluation/split.py`, `metrics.py` | Patient split, MAE, deviance |
| `config/project.yaml` | Feature column lists |
| `outputs/results.json` | **All result numbers for the report** |
| `report/final_report.Rmd` | Optional knit-to-PDF template (ggplot2) |
| `slides/` | HTML slide deck |
| `website/` | Interactive results viewer |

---

## Syllabus checklist (final submission)

- [ ] PDF report ≤ 5 pages (R Markdown preferred)
- [ ] Abstract, intro, methods, results, discussion, references
- [ ] GitHub link **inside** the report
- [ ] ggplot2 figures (LOS distribution + model MAE comparison)
- [ ] Member contributions + AI disclosure
- [ ] Do **not** host large raw CSV on GitHub — cite UCI download instead

---

## Authors

Aayush Sheth & Lizi Yang — BIOSTAT 625, University of Michigan.

</details>
