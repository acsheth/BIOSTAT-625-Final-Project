# Lizi revision of the hospital length of stay project

This directory contains an additive revision of the analysis and report. Every upstream file outside this directory is preserved. Start here for the revised results; the original README, outputs, report, website and slides describe the earlier analysis.

## Reproduce

Use Python 3.10 in a separate environment to reproduce the tested package versions in `requirements.txt` in this directory. Newer Python versions may require newer NumPy and a fresh environment check. From the repository root:

```sh
python -m venv .venv-revision
# macOS/Linux
source .venv-revision/bin/activate
# Windows PowerShell instead: .venv-revision\Scripts\Activate.ps1
python -m pip install -r lizi_revision/requirements.txt
python -m lizi_revision.validate
python -m lizi_revision.analysis
python -m lizi_revision.supplement
python -m lizi_revision.verify_outputs
Rscript lizi_revision/figures.R
Rscript -e 'rmarkdown::render("lizi_revision/report/final_report.Rmd", output_format="all")'
```

For comparable single-thread timing set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` before Python starts. The RF uses `n_jobs=1`. Install R packages `ggplot2`, `dplyr`, `tidyr`, `jsonlite`, `knitr`, `rmarkdown`; PDF rendering also needs Pandoc and a LaTeX installation. Word output is produced by the same R Markdown source. See `outputs/run_metadata.json` and `outputs/r_environment.txt` for actual versions and the data checksum.

`verify_outputs` checks the locally retained prediction file. It also checks original-file integrity when the local snapshot branch is available; in a fresh clone, use the recorded upstream commit as the integrity baseline. `write_notes` regenerates the email and PR text from the results. `report/style_word.py` optionally applies compact Word formatting after rendering; the tested Word file includes this formatting.

The input is `diabetic_data.csv` at the repository root. It is already present in the upstream snapshot. Alternatively download the official UCI dataset at https://archive.ics.uci.edu/dataset/296/diabetes. This revision adds no raw-data copy. Test predictions with patient identifiers remain local, are gitignored, and are excluded from distribution archives.

## Methods

- Three nested feature sets: conservative admission-oriented administrative/demographic/prior-utilization variables; diagnosis sensitivity; full encounter including discharge disposition and accumulated activity. None is timestamp-verified by this dataset.
- Remove weight from all three sets because of extreme missingness; diagnosis codes are represented by chapters only, avoiding redundant raw-code dummies. Literal lab category `None` means no test and is preserved. Other missing categories receive an explicit missing level.
- Treat admission and discharge IDs as categorical. Scale continuous counts with training-only standard deviations; do not center sparse predictors.
- Keep the original seeded patient-level holdout. Refit preprocessing separately within each of three grouped CV folds. Tune L1 and L2 penalties independently on training-fold MAE. RF retains upstream tree/depth/leaf settings as a fixed benchmark.
- Add a median baseline for MAE. Report paired patient-cluster bootstrap intervals using 1,000 resamples. These intervals describe test-patient sampling variability conditional on fitted models, not training variability or prospective validation.
- Add an L1 solver with backtracking and explicit KKT stopping diagnostics. Validate on simulated data against an independently formulated bound-constrained SciPy optimizer for both zero and positive L1 penalties. This is numerical validation, not proof for every possible design.
- Report fit, prediction, preprocessing and tuning time separately. Supplemental scaling benchmarks use three fits per model/sample size on a fixed admission design matrix; preprocessing and tuning are excluded, and no prediction-quality claims are made from these subsets.
- Exploratory permutation importance shuffles each original admission variable three times before transformation. Correlated predictors can dilute importance; the rankings are predictive associations, not causal effects, and are not used for feature selection or tuning.

The source cohort excludes stays outside 1–14 days. It is not documented as top-coded or right-censored. Poisson regression is used as a positive conditional-mean model; a bounded, overdispersed LOS outcome does not imply a correctly specified Poisson distribution. No Poisson coefficient standard errors or distributional inference are claimed.

## Outputs

`outputs/model_metrics.csv` has full-precision metrics and intervals; `cv_results.csv` has all tuning folds. Other CSVs contain paired comparisons, LOS counts, missingness, feature definitions, errors by actual LOS, solver histories, runtime scaling and permutation results. `validation.json` records numerical checks. Figures are generated with ggplot2 as PNG and PDF; the report reads the same CSVs rather than manually copied metrics.

## Collaborating without overwriting the original

The source snapshot is upstream commit `079deb626afc0cd42212513c89ad7d5dd380a358`. A local snapshot commit is not a clone of the upstream Git history. The supplied additive patch can be applied in a real clone and committed on a new branch; do not force-push the local snapshot history.

If you have write access, push a feature branch in the shared repository. Otherwise fork it into your GitHub account and push the branch to your fork. Open a pull request against `acsheth/BIOSTAT-625-Final-Project:main`; leave merging to review. Keeping this directory additive is a project preference, while the branch and pull request provide standard review/history isolation.

```sh
git clone https://github.com/acsheth/BIOSTAT-625-Final-Project.git
cd BIOSTAT-625-Final-Project
git switch -c lizi/methods-validation
git apply --check /path/to/lizi_revision.patch
git apply /path/to/lizi_revision.patch
git add lizi_revision
git commit -m "Add isolated methods revision and reproduced report"
# With collaborator access:
git push -u origin lizi/methods-validation
# Without it, add your fork as a remote and push this branch there.
```

## Scope and review

This revision concentrates on feature timing, validation and the custom computational contribution. XGBoost and prolonged-stay classification are deferred. The original test set has already been examined; the revised analysis is therefore a methodological reanalysis, not an untouched confirmatory test. Human authors should review the final report, contribution statement and AI disclosure before submission. No email is sent by these scripts.
