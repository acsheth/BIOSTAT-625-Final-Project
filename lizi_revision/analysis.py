"""Run from repository root: python -m lizi_revision.analysis.

All newly generated files stay under lizi_revision. No upstream file is written.
"""
from __future__ import annotations
import hashlib
import json
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from scipy import sparse
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from .solver import L1Poisson
from .data_access import data_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / 'outputs'
SEED = 625
ALPHAS = [1e-5, 1e-4, 1e-3, 1e-2, 0.1, 1.0]
BASE = ['race', 'gender', 'age', 'admission_type_id', 'admission_source_id',
        'payer_code', 'medical_specialty', 'number_outpatient', 'number_emergency',
        'number_inpatient']
DIAG = ['diag_1_chapter', 'diag_2_chapter', 'diag_3_chapter', 'number_diagnoses']
EXTRA = ['discharge_disposition_id', 'num_lab_procedures', 'num_procedures',
         'num_medications', 'max_glu_serum', 'A1Cresult', 'change', 'diabetesMed']
FEATURES = {'admission': BASE, 'diagnosis_sensitivity': BASE + DIAG,
            'full_encounter': BASE + DIAG + EXTRA}
NUMERIC = {'number_outpatient', 'number_emergency', 'number_inpatient',
           'number_diagnoses', 'num_lab_procedures', 'num_procedures', 'num_medications'}


def chapter(code):
    if pd.isna(code):
        return 'missing'
    s = str(code).strip().upper()
    if s.startswith('V'):
        return 'supplementary_factors'
    if s.startswith('E'):
        return 'external_causes'
    try:
        n = int(s.split('.')[0])
    except ValueError:
        return 'other'
    bins = [(1,139,'infectious'), (140,239,'neoplasms'), (240,279,'endocrine'),
            (280,289,'blood'), (290,319,'mental'), (320,389,'nervous'),
            (390,459,'circulatory'), (460,519,'respiratory'), (520,579,'digestive'),
            (580,629,'genitourinary'), (630,679,'pregnancy'), (680,709,'skin'),
            (710,739,'musculoskeletal'), (740,759,'congenital'),
            (760,779,'perinatal'), (780,799,'symptoms'), (800,999,'injury')]
    return next((name for lo, hi, name in bins if lo <= n <= hi), 'other')


def load_data(path):
    # Preserve literal "None" in lab-result columns: it means no test, not unknown.
    df = pd.read_csv(path, keep_default_na=False, low_memory=False,
                     na_values=['?', 'NULL', '', 'Unknown/Invalid'])
    for c in ['admission_type_id', 'admission_source_id', 'discharge_disposition_id']:
        df[c] = df[c].astype(str)
    for c in ['diag_1', 'diag_2', 'diag_3']:
        df[c + '_chapter'] = df[c].map(chapter)
    return df


def preprocessor(cols):
    cats = [c for c in cols if c not in NUMERIC]
    nums = [c for c in cols if c in NUMERIC]
    return ColumnTransformer([
        ('cat', Pipeline([('missing', SimpleImputer(strategy='constant', fill_value='missing')),
                          ('encode', OneHotEncoder(handle_unknown='ignore', sparse_output=True))]), cats),
        ('num', Pipeline([('missing', SimpleImputer(strategy='median')),
                          ('scale', StandardScaler(with_mean=False))]), nums)
    ], sparse_threshold=1.0)


def score(y, pred):
    if not np.all(np.isfinite(pred)) or np.any(pred <= 0):
        raise ValueError('Predictions must be finite and positive')
    return {'mae': float(mean_absolute_error(y, pred)),
            'poisson_deviance': float(mean_poisson_deviance(y, pred))}


def make_model(name, alpha=None):
    if name == 'custom_l1':
        return L1Poisson(alpha=alpha)
    if name == 'sklearn_l2':
        return PoissonRegressor(alpha=alpha, solver='newton-cholesky', max_iter=1000, tol=1e-7)
    if name != 'random_forest':
        raise ValueError(f'Unknown model: {name}')
    return RandomForestRegressor(n_estimators=120, max_depth=14, min_samples_leaf=40,
                                 random_state=SEED, n_jobs=1)


def fit_checked(model, X, y):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', ConvergenceWarning)
        model.fit(X, y)
    if any(issubclass(w.category, ConvergenceWarning) for w in caught):
        raise RuntimeError('Package solver did not converge')
    for warning in caught:
        warnings.warn(str(warning.message), warning.category)
    if hasattr(model, 'converged_') and not model.converged_:
        raise RuntimeError(f'Custom solver failed KKT convergence: {model.kkt_residual_}')
    return model


def main():
    OUT.mkdir(exist_ok=True)
    path = data_path()
    df = load_data(path)
    y = df.time_in_hospital.to_numpy(float)
    groups = df.patient_nbr.to_numpy()
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=SEED).split(df, groups=groups))
    assert not set(groups[tr]) & set(groups[te])
    train, test = df.iloc[tr], df.iloc[te]
    yt, ye, gt, ge = y[tr], y[te], groups[tr], groups[te]
    folds = list(GroupKFold(n_splits=3).split(train, yt, gt))
    for a, b in folds:
        assert not set(gt[a]) & set(gt[b])
    assert 'discharge_disposition_id' not in FEATURES['admission']
    assert not set(DIAG) & set(FEATURES['admission'])
    pd.DataFrame({'column': df.columns, 'missing_n': df.isna().sum().values,
                  'missing_pct': df.isna().mean().values * 100}).to_csv(OUT/'missingness.csv', index=False)
    pd.DataFrame({'days': np.arange(1, 15), 'n': df.time_in_hospital.value_counts().reindex(range(1,15),fill_value=0)}).to_csv(OUT/'los_distribution.csv',index=False)
    pd.DataFrame([{'feature_set': name, 'variable': c,
                   'encoding': 'scaled numeric' if c in NUMERIC else 'categorical one-hot',
                   'timing': ('administrative admission-oriented; no timestamps' if c in BASE else
                              'timing uncertain' if c in DIAG else 'post-admission or full encounter')}
                  for name, cols in FEATURES.items() for c in cols]).to_csv(OUT/'feature_definitions.csv',index=False)
    summary = {'n_encounters': len(df), 'n_patients': int(df.patient_nbr.nunique()),
               'mean_los': float(y.mean()), 'variance_los': float(y.var()),
               'pct_los_ge_7': float((y>=7).mean()*100),
               'train_encounters': len(tr), 'test_encounters': len(te),
               'train_patients': int(len(set(gt))), 'test_patients': int(len(set(ge))),
               'patient_overlap': 0, 'fold_patient_overlaps': [0]*3}
    metrics, cv_rows, losses, bylos = [], [], [], []
    predictions = {}
    for fs, cols in FEATURES.items():
        print(f'Feature set {fs}', flush=True)
        start = time.perf_counter()
        # Every fold gets a new transformer fitted only on its training patients.
        fold_mats = []
        for fold, (a,b) in enumerate(folds):
            prep = preprocessor(cols)
            xa = sparse.csr_matrix(prep.fit_transform(train.iloc[a][cols]))
            xb = sparse.csr_matrix(prep.transform(train.iloc[b][cols]))
            fold_mats.append((xa, xb, yt[a], yt[b]))
        cv_prep_seconds = time.perf_counter() - start
        selected, tuning_times = {}, {}
        for name in ['custom_l1', 'sklearn_l2']:
            start = time.perf_counter()
            scores = []
            for alpha in ALPHAS:
                vals = []
                for fold, (xa, xb, ya, yb) in enumerate(fold_mats):
                    model = fit_checked(make_model(name, alpha), xa, ya)
                    val = score(yb, model.predict(xb))
                    vals.append(val['mae'])
                    cv_rows.append({'feature_set': fs, 'model': name, 'alpha': alpha,
                                    'fold': fold+1, **val,
                                    'n_iter': int(getattr(model,'n_iter_',0)),
                                    'kkt_residual': getattr(model,'kkt_residual_',None)})
                scores.append(float(np.mean(vals)))
            selected[name] = ALPHAS[int(np.argmin(scores))]
            tuning_times[name] = time.perf_counter() - start
            print(f'  {name} alpha={selected[name]} CV MAE={min(scores):.4f}',flush=True)
        prep = preprocessor(cols)
        start = time.perf_counter()
        xt = sparse.csr_matrix(prep.fit_transform(train[cols]))
        xe = sparse.csr_matrix(prep.transform(test[cols]))
        prep_seconds = time.perf_counter() - start
        for name in ['mean_baseline', 'median_baseline', 'custom_l1', 'sklearn_l2', 'random_forest']:
            if name.endswith('baseline'):
                start = time.perf_counter()
                constant = float(np.mean(yt) if name.startswith('mean') else np.median(yt))
                fit_seconds = time.perf_counter() - start
                start = time.perf_counter()
                pred = np.full(len(ye), constant)
                predict_seconds = time.perf_counter() - start
                model = None
            else:
                model = make_model(name, selected.get(name))
                start = time.perf_counter()
                fit_checked(model, xt, yt)
                fit_seconds = time.perf_counter() - start
                start = time.perf_counter()
                pred = model.predict(xe)
                predict_seconds = time.perf_counter() - start
            predictions[fs+'__'+name] = pred
            row = {'feature_set': fs, 'model': name, **score(ye,pred),
                   'alpha': selected.get(name), 'n_features': xt.shape[1],
                   'fit_seconds': fit_seconds, 'predict_seconds': predict_seconds,
                   'preprocess_seconds': prep_seconds,
                   'cv_preprocess_seconds': cv_prep_seconds,
                   'tuning_seconds': tuning_times.get(name,0),
                   'n_iter': int(getattr(model,'n_iter_',0)),
                   'converged': bool(getattr(model,'converged_',True)),
                   'kkt_residual': getattr(model,'kkt_residual_',None),
                   'n_nonzero': int(np.count_nonzero(model.coef_)) if hasattr(model,'coef_') else None}
            metrics.append(row)
            print(f'  {name} test MAE={row["mae"]:.4f}; fit={fit_seconds:.2f}s',flush=True)
            if name == 'custom_l1':
                losses.extend([{'feature_set':fs,**h} for h in model.history_])
            for days in range(1,15):
                mask = ye == days
                bylos.append({'feature_set':fs,'model':name,'days':days,'n':int(mask.sum()),
                              'mae':float(np.abs(ye[mask]-pred[mask]).mean()),
                              'mean_prediction':float(pred[mask].mean())})
        # Checkpoint each complete feature set.
        pd.DataFrame(metrics).to_csv(OUT/'model_metrics.csv',index=False)
        pd.DataFrame(cv_rows).to_csv(OUT/'cv_results.csv',index=False)
    # Paired patient-cluster bootstrap, keeping all encounters for sampled patients.
    unique, inv = np.unique(ge,return_inverse=True)
    keys = list(predictions)
    counts = np.bincount(inv)
    err_sums = np.stack([np.bincount(inv,weights=np.abs(ye-predictions[k])) for k in keys])
    rng = np.random.default_rng(SEED)
    draws = np.empty((1000,len(keys)))
    for b in range(1000):
        weights = np.bincount(rng.integers(len(unique),size=len(unique)),minlength=len(unique))
        draws[b] = (err_sums @ weights) / (counts @ weights)
    for row in metrics:
        j = keys.index(row['feature_set']+'__'+row['model'])
        row['mae_ci_low'], row['mae_ci_high'] = np.quantile(draws[:,j],[.025,.975]).tolist()
    contrasts = []
    for name in ['custom_l1','sklearn_l2','random_forest']:
        for other in ['diagnosis_sensitivity','full_encounter']:
            a,b = keys.index('admission__'+name),keys.index(other+'__'+name)
            gap = draws[:,a] - draws[:,b]
            contrasts.append({'model':name,'comparison':'admission minus '+other,
                              'mae_reduction':float(np.mean(np.abs(ye-predictions[keys[a]]))-np.mean(np.abs(ye-predictions[keys[b]]))),
                              'ci_low':float(np.quantile(gap,.025)), 'ci_high':float(np.quantile(gap,.975))})
    pd.DataFrame(metrics).to_csv(OUT/'model_metrics.csv',index=False)
    pd.DataFrame(contrasts).to_csv(OUT/'paired_comparisons.csv',index=False)
    pd.DataFrame(losses).to_csv(OUT/'solver_history.csv',index=False)
    pd.DataFrame(bylos).to_csv(OUT/'error_by_los.csv',index=False)
    # Kept locally for verification; omitted from Git and distributable archives.
    np.savez_compressed(OUT/'predictions_private.npz', y=ye, patient_id=ge, **predictions)
    metadata = {'upstream_commit':'079deb626afc0cd42212513c89ad7d5dd380a358',
                'data_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'python':sys.version, 'executable':sys.executable,'platform':platform.platform(),
                'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,
                'scikit_learn':sklearn.__version__,'seed':SEED,'alpha_grid':ALPHAS,
                'cv_folds':3,'bootstrap_replicates':1000,'rf_n_jobs':1,
                'feature_sets':FEATURES,'summary':summary,
                'notes':['No post-hoc test-set model tuning.',
                         'RF settings fixed to upstream; Poisson penalties tuned separately.',
                         'No performance clipping to 1-14 days.',
                         'Timing is one final fit, not a repeated speed benchmark.',
                         'Patient-grouped holdout is reused from original design; it is not a new external validation.']}
    (OUT/'run_metadata.json').write_text(json.dumps(metadata,indent=2))
    print('Completed analysis and 1000 paired patient-cluster bootstrap replicates.',flush=True)


if __name__ == '__main__':
    main()
