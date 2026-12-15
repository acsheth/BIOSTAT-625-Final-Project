# Review of the revision

## High priority corrections

| Topic | Earlier analysis | Revised analysis |
|---|---|---|
| Prediction timeline | Admission set includes discharge disposition and encounter diagnoses | Conservative admission set excludes discharge and diagnoses; diagnoses form a separate sensitivity set; discharge appears only in full encounter |
| Categorical identifiers | Admission/discharge IDs treated as continuous numbers | One-hot categorical representation |
| Internal validation | Preprocessor fitted on all outer-training rows before CV | A fresh transformer is fitted inside each training fold |
| Independent penalties | L2 benchmark reuses the selected L1 alpha | L1 and L2 alpha selected independently with the same grouped folds |
| Optimization evidence | Iteration counts hit 400; convergence status not exported | Backtracking, accelerated proximal updates, KKT checks, numerical reference checks, and exported histories |
| Absolute-error baseline | Training mean only | Both training mean and training median |
| Runtime interpretation | Timing scopes differ across models | Fit, prediction, preprocessing, and tuning timed separately; repeated scaling experiment |
| LOS restriction | Capped/censored terminology | Explicit source inclusion criterion of 1–14-day stays |
| Leakage interpretation | Difference treated as the amount of leakage | Descriptive comparison of available information; no causal attribution |

## Additional deliberate choices

Weight is removed consistently because missingness is extreme. Diagnosis chapters replace raw-code dummies in the revised sets. Numeric counts are scaled within training folds. Missing categories remain explicit; literal laboratory `None` remains the no-test category. The revised ICD mapping separates perinatal codes 760–779 from symptom codes 780–799. These preprocessing changes mean a difference from the earlier results cannot be attributed to a single correction.

The RF architecture is kept fixed rather than introducing an additional tuning search. The original patient holdout and seed are retained, enabling a transparent reanalysis, but that holdout was previously inspected and is not an untouched confirmatory evaluation. Bootstrap intervals condition on the fitted models. Exploratory variable importance is not causal evidence.

## What stays intact

All original source code, configuration, outputs, README, report template, slides, website and proposal stay byte-for-byte unchanged. The inherited large raw CSV is excluded from this submission branch to satisfy the assignment; a checksum-verified downloader stores it locally in an ignored directory. Upstream main and history remain intact. The new Python modules, R figures, report, verification records and communication draft live only under `lizi_revision/`.

## Scope decisions

XGBoost and prolonged-stay classification are deferred. Original web/slide outputs are not refreshed because they describe the original version; this directory is the authoritative entry point for the revised version. The revised report includes actual results for feature availability, numerical validation, runtime scaling and exploratory importance.

## Before submission

Read the rendered report and confirm the division of work and complete AI-use disclosure, with ChatGPT as the declared tool and prompt/output histories retained until grades are issued. The automated run verifies calculations and selected numerical properties; it does not substitute for the authors understanding the code or reviewing the conclusions. No email is sent automatically. No branch is merged into upstream main.

## Review of the report editing approach

The earlier revision changed the outline too extensively. The current version edits the supplied Aayush Word report directly, preserving the title, six numbered sections, original introduction and cohort description, and tracking changed wording and table values in a separate Word copy. The submission PDF is generated using R Markdown. Claims of superior MAE, substantial sparsity, an exact leakage amount, or equivalent-objective speed comparisons are not supported and have been removed or qualified.
