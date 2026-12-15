# Add isolated methods revision and reproduced LOS report

The original admission feature set includes discharge disposition, and preprocessing is fitted before the internal CV split. This additive revision separates prediction timelines, fits preprocessing within folds, and reruns the analysis with explicit convergence and numerical validation.

All new work lives under `lizi_revision/`. Original code and documentation are preserved. The inherited large raw CSV is excluded from this submission branch, as required by the assignment; a checksum-verified downloader provides a local ignored copy. Upstream main and history remain intact. The revised README identifies the new results as authoritative for this version; original website and slides retain the earlier analysis.

## Changes

- Conservative admission, diagnosis sensitivity and full-encounter sets; categorical admission/discharge IDs; explicit missingness handling.
- Separate grouped-CV selection of L1 and L2 penalties; mean and median baselines; fixed upstream RF architecture.
- Backtracking accelerated L1 solver, KKT diagnostics and independent SciPy reference checks.
- Paired patient-cluster bootstrap intervals, LOS-specific errors, runtime scaling and exploratory variable permutation importance.
- Data-driven report in PDF/Word/R Markdown, ggplot2 figures, CSV outputs and environment records.

## Results

Admission RF MAE: 2.2478 days; median baseline: 2.2355; full-encounter RF: 1.6942. The paired admission-to-full MAE reduction is 0.5536 days (95% interval 0.5340–0.5742). The gap describes this retrospective feature-set comparison, not a causal estimate or prospective performance.

## Validation

Ran `python -m lizi_revision.validate`, `python -m lizi_revision.analysis`, `python -m lizi_revision.supplement`, `python -m lizi_revision.verify_outputs`, and the R figure/report builds. Numerical reference checks cover zero and positive L1 penalties; patient overlap is zero; CV and final custom fits pass KKT checks; saved metrics match local predictions. Original file integrity is recorded in `outputs/verification.json`.

## Limits

Historical cohort, no verified feature timestamps, source inclusion restricted to 1–14 days, previously inspected holdout, and configuration-specific timings. Bootstrap intervals condition on fitted models. Authors should review contribution and AI-use statements before submission. No automatic merge is requested.
