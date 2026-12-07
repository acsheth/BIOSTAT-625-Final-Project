# Predicting Hospital Length of Stay in Patients with Diabetes

**Aayush Sheth & Lizi** · BIOSTAT 625 · Professor Hui Jiang

Model performance, **computational efficiency**, and **information leakage** using the [UCI Diabetes 130-US Hospitals](https://archive.ics.uci.edu/dataset/296/diabetes) dataset (101,766 encounters, 71,518 patients).

**Repository:** [biostat-625-code-project](https://cursor.com/codebase/aayush-chetan-sheth/biostat-625-code-project) (private Cursor-hosted repo)

```bash
git clone https://origin.cursor.com/aayush-chetan-sheth/biostat-625-code-project.git
```

---

## Quick start

```bash
cd "Final Project - Final"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m scripts.run_pipeline
```

This trains models on **admission-only** and **full-encounter** features and writes:

- `outputs/results.json`
- `website/data/results.json` (powers the interactive site)

### View the interactive website

Serve over HTTP so the results JSON loads correctly:

```bash
cd website
python -m http.server 8080
```

Open [http://localhost:8080](http://localhost:8080) — toggle feature set, dark mode, and prolonged-LOS threshold on the histogram.

### Present the slide deck (10 slides)

```bash
cd slides
python -m http.server 8081
```

Open [http://localhost:8081](http://localhost:8081)

| Keys | Action |
|------|--------|
| → / Space | Next slide |
| ← | Previous slide |
| F | Fullscreen |
| Ctrl+P | Print / save as PDF (one slide per page) |

Slide outline matches `slides/index.html` (see below).

---

## Do the results make sense?

| Observation | Interpretation |
|---------------|----------------|
| Mean baseline **MAE ≈ 2.34 days** | Predicting global mean LOS (~4.4) on a 1–14 scale yields errors of a few days — a sensible ceiling. |
| Admission models **MAE ≈ 2.0–2.2** | Modest improvement; many drivers are unmeasured at admission. |
| Full-encounter **MAE ≈ 1.7** | Labs, procedures, and meds accumulate during the stay → better retrospective fit (leakage), not admission-time foresight. |
| RF gap **≈ 0.32 days** | Difference between admission and full random forest on the same patient hold-out quantifies optimism from post-admission variables. |

Earlier runs showed L1 Poisson equal to the mean baseline due to a **penalty scaling bug** (fixed in `src/models/l1_poisson.py`). Current admission custom L1 MAE is ~**2.17** with GroupKFold-tuned α.

---

## Slide deck outline (10 slides)

| # | Title | Content |
|---|--------|---------|
| 1 | Title | Project name, authors, instructor |
| 2 | Motivation | Why LOS; leakage vs deployment |
| 3 | Research questions | Three RQs from the proposal |
| 4 | Data | UCI cohort, N, LOS range, predictors |
| 5 | Methods pipeline | EDA → chapters → splits → models |
| 6 | Feature sets | Admission-only vs full encounter |
| 7 | Models | Baseline, L1 Poisson (scratch), sklearn, RF |
| 8 | Results | MAE table; leakage gap |
| 9 | Computation | Runtimes, interpretability next steps |
| 10 | Limitations | Censoring, dates, prolonged-stay extension |

Speaker notes: use the expandable “Do these results make sense?” section on the website for Q&A.

---

## Repository layout

| Path | Purpose |
|------|---------|
| `src/data/` | Load CSV, ICD chapters, admission vs full features |
| `src/models/l1_poisson.py` | L1-regularized Poisson (proximal gradient, sparse X) |
| `src/evaluation/` | Metrics, patient splits, GroupKFold α tuning |
| `scripts/run_pipeline.py` | Train/evaluate and export JSON |
| `website/` | Interactive project site |
| `slides/` | 10-slide HTML presentation |
| `config/project.yaml` | Feature lists and hyperparameters |

---

## Methods (updated vs proposal)

1. **Two feature timelines** — admission (prospective) vs full encounter (leakage analysis).
2. **Patient-grouped 80/20 split** — no patient appears in both train and test.
3. **GroupKFold (3 folds)** on training patients to select L1 penalty α.
4. **Custom L1 Poisson** — proximal gradient with intercept refit; objective aligned with sklearn mean deviance + α‖β‖₁.
5. **Benchmarks** — `PoissonRegressor`, random forest; MAE + Poisson deviance; fit times logged.
6. **Planned** — XGBoost, runtime vs sample size, prolonged LOS (≥7 d) classification.

---

## Data files (local)

- `diabetic_data.csv`
- `IDS_mapping.csv`

---

## Authors

Aayush Sheth & Lizi — University of Michigan, BIOSTAT 625, Fall 2025.