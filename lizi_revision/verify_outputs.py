"""Verify saved metrics against local predictions and original-file integrity."""
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'lizi_revision'/'outputs'


def main():
    m=pd.read_csv(OUT/'model_metrics.csv')
    cv=pd.read_csv(OUT/'cv_results.csv')
    h=pd.read_csv(OUT/'solver_history.csv')
    private=np.load(OUT/'predictions_private.npz')
    assert len(m)==15 and len(cv)==108
    for _,r in m.iterrows():
        pred=private[r.feature_set+'__'+r.model]
        assert np.isclose(mean_absolute_error(private['y'],pred),r.mae,atol=1e-12,rtol=0)
        assert np.isclose(mean_poisson_deviance(private['y'],pred),r.poisson_deviance,atol=1e-12,rtol=0)
        assert np.isfinite([r.mae_ci_low,r.mae_ci_high]).all()
    assert m.converged.all()
    assert (m.loc[m.model=='custom_l1','kkt_residual']<=1e-4).all()
    assert (cv.loc[cv.model=='custom_l1','kkt_residual']<=1e-4).all()
    for _, history in h.groupby('feature_set'):
        assert (np.diff(history.objective)<=1e-10).all()
    original=json.loads((ROOT/'outputs'/'results.json').read_text())
    assert abs(m.iloc[0].mae-original['feature_sets']['admission']['models']['mean_baseline']['mae'])<1e-12
    # Compare every baseline-tracked file to the local upstream snapshot commit.
    upstream='079deb626afc0cd42212513c89ad7d5dd380a358'
    probe=subprocess.run(['git','cat-file','-e',upstream+'^{commit}'],cwd=ROOT,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    baseline=upstream if probe.returncode==0 else subprocess.check_output(
        ['git','rev-parse','main'],cwd=ROOT,text=True).strip()
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',baseline],cwd=ROOT,text=True).splitlines()
    hashes={}
    for name in names:
        expected=subprocess.check_output(['git','show',baseline+':'+name],cwd=ROOT)
        actual=(ROOT/name).read_bytes()
        assert actual==expected, 'Original file changed: '+name
        hashes[name]=hashlib.sha256(actual).hexdigest()
    receipt={'passed':True,'model_rows_verified':len(m),'cv_rows_verified':len(cv),
             'original_files_verified_unchanged':len(names),'baseline_local_commit':baseline,
             'upstream_commit':'079deb626afc0cd42212513c89ad7d5dd380a358',
             'original_sha256':hashes,'checks':['metrics recomputed from local predictions',
               'all final and CV custom KKT residuals within threshold',
               'all recorded custom objective paths monotone',
               'original mean baseline reproduced','original files byte-identical']}
    (OUT/'verification.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({k:v for k,v in receipt.items() if k!='original_sha256'},indent=2))


if __name__=='__main__':
    main()
