# Copy everything below the line into ChatGPT

---

You are helping create a **10-slide academic presentation** for a biostatistics course (BIOSTAT 625). Please output a **downloadable PowerPoint file (.pptx)** if your environment supports file generation. If you cannot create a .pptx, provide **complete slide-by-slide content** (title, 3–5 bullets max per slide, speaker notes) formatted so I can paste into PowerPoint quickly, and suggest a clean layout (title + bullets, one chart on slide 8).

## Design requirements
- Professional, minimal, readable (dark teal / white or light background — no clipart, no busy templates).
- Font: sans-serif titles, consistent sizes; **no more than 5 bullets per slide**.
- Include **one results table** on slide 8 and **one simple bar chart idea** (LOS distribution peaked at 3 days, or MAE by model).
- Add **speaker notes** (2–4 sentences) under each slide.

## Project metadata
- **Title:** Predicting Hospital Length of Stay in Patients with Diabetes: Model Performance, Computational Efficiency, and Information Leakage
- **Authors:** Aayush Sheth and Lizi
- **Course:** BIOSTAT 625
- **Instructor:** Professor Hui Jiang
- **Institution:** University of Michigan
- **Dataset:** Diabetes 130-US Hospitals for Years 1999–2008, UCI Machine Learning Repository (https://archive.ics.uci.edu/dataset/296/diabetes)

---

## Slide 1 — Title
- Project title (full)
- Authors, course, instructor, institution
- One-line subtitle: model performance, computational efficiency, and information leakage

**Speaker notes:** Introduce the team and frame the talk: we predict LOS but focus on what happens when models use information only available after admission.

---

## Slide 2 — Motivation
- Accurate LOS forecasts support bed capacity, staffing, and discharge planning.
- Diabetes hospitalizations are common and resource-intensive.
- Models built with **in-hospital** variables can appear accurate but fail at **admission-time** deployment.
- Core idea: compare admission-only vs full-encounter predictors to study **information leakage**.

**Speaker notes:** Emphasize that better metrics are not always “better models” if predictors are not available when decisions must be made.

---

## Slide 3 — Research questions
1. How does including information collected **during hospitalization** affect LOS prediction performance?
2. How do **regularized statistical models** and **machine learning** compare in predictive accuracy and computational efficiency?
3. Which patient and clinical characteristics are most informative for LOS prediction?

**Speaker notes:** Link RQ1 to leakage, RQ2 to our custom L1 Poisson vs sklearn vs random forest, RQ3 to LASSO coefficients and RF importance (planned).

---

## Slide 4 — Data
- 101,766 hospital **encounters**, 71,518 unique **patients**
- Outcome: `time_in_hospital`, **1–14 days** (capped); mean **4.4 days**; **20.8%** with LOS ≥ 7 days
- Predictors: demographics, admission type/source/disposition, prior utilization (outpatient, ED, inpatient), ICD-9 diagnoses (grouped into clinical chapters), plus in-hospital labs, procedure counts, medications, glucose/A1c, treatment changes
- ID mapping file for admission/discharge codes

**Speaker notes:** Mention data age (1999–2008) as a limitation preview; LOS is right-censored at 14.

---

## Slide 5 — Methods overview
- Exploratory analysis; treat ?, NULL as missing
- Group ICD-9 diagnosis codes into broader **clinical chapters**
- Two feature sets: **admission-only** vs **full encounter**
- **80/20 train/test split by patient** (no patient in both sets)
- **3-fold GroupKFold** on training patients to tune L1 penalty α; preprocessing fit on training only
- Metrics: **MAE (days)** and **mean Poisson deviance**

**Speaker notes:** Stress patient-grouped validation — multiple rows per patient require grouping to avoid optimistic bias.

---

## Slide 6 — Feature sets & leakage design
**Admission-only (prospective):**
- Demographics, insurance, admission variables, prior utilization, diagnosis chapters

**Full encounter (leakage analysis, not for deployment):**
- Adds num_lab_procedures, num_procedures, num_medications, max_glu_serum, A1Cresult, change, diabetesMed

- Full set shows how much apparent accuracy may come from **post-admission** information

**Speaker notes:** Full-encounter model answers “how optimistic could we get?” not “what should we deploy at admission?”

---

## Slide 7 — Models & computational contribution
- **Mean baseline** — predict training mean
- **L1-regularized Poisson regression (implemented from scratch)** — proximal gradient descent, sparse design matrices, intercept refit; validated against sklearn `PoissonRegressor`
- **Random forest** — nonlinear benchmark (XGBoost planned)
- Computational focus: runtime, convergence, numerical agreement with established software

**Speaker notes:** Highlight custom L1 as the main computational contribution; sparse one-hot encoding for high-cardinality diagnoses.

---

## Slide 8 — Results (20% patient hold-out)

Include this table on the slide (round MAE to 2 decimals):

| Feature set   | Model                 | MAE (days) |
|---------------|------------------------|------------|
| Admission     | Mean baseline          | 2.34       |
| Admission     | L1 Poisson (scratch)   | 2.17       |
| Admission     | Poisson (sklearn)      | 1.98       |
| Admission     | Random forest          | 2.00       |
| Full encounter| L1 Poisson (scratch)   | 1.93       |
| Full encounter| Poisson (sklearn)      | 1.70       |
| Full encounter| Random forest          | 1.68       |

- **Random forest MAE gap (admission vs full): ~0.32 days** — summarizes leakage-driven optimism on the same held-out patients
- Mean baseline ~2.3 days MAE is plausible for a 1–14 day outcome; admission models improve modestly; full encounter improves more

**Speaker notes:** Interpret gap as leakage signal, not necessarily causal; Poisson deviance trends match MAE (lower is better).

---

## Slide 9 — Computation & interpretability
- Example train times (full training set): custom L1 Poisson ~17s (admission), sklearn Poisson ~11s; random forest ~82s (admission)
- Custom model: ~2200 nonzero coefficients after L1 at α = 1e-5
- Next steps: benchmark vs sample size, coefficient paths / feature importance, XGBoost comparison
- Extension (time permitting): **prolonged stay** classification (LOS ≥ 7 days)

**Speaker notes:** Trade-off — GLMs faster and interpretable; RF slower but flexible; efficiency matters at hospital scale.

---

## Slide 10 — Limitations, conclusions & thank you
**Limitations:**
- Dated cohort (1999–2008); LOS capped at 14 days
- No precise timestamps for when clinical variables were measured
- Substantial missingness (e.g., weight, specialty)

**Conclusions:**
- Full-encounter features improve apparent accuracy; part of the gain reflects **information leakage**
- Admission-only models are the relevant benchmark for real deployment
- Custom L1 Poisson achieves reasonable accuracy with explicit regularization and efficient sparse computation

**Thank you / Questions**

**Speaker notes:** Reiterate main message for instructor: we quantified leakage with a patient-level hold-out and parallel feature timelines.

---

## Final instructions for you (ChatGPT)
1. Build the **10 slides** exactly as outlined above.
2. If you can export **.pptx**, do that and provide the file.
3. If not, output each slide as: **Slide number | Title | Bullets | Speaker notes**.
4. Suggest **one figure** for slide 4 or 8: LOS histogram (counts highest at 3 days) OR grouped bar chart of MAE by model for admission vs full.
5. Keep total presentation ~10–12 minutes speaking time.