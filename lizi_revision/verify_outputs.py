"""Verify saved metrics against local predictions and original-file integrity."""
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance
from .data_access import data_path, EXPECTED_SHA256

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'lizi_revision'/'outputs'


def verify_original_bytes(name, actual, expected):
    """Check exact original bytes, including the README preserved inside the landing page."""
    if hashlib.sha256(actual).hexdigest()==expected:
        return False
    if name=='README.md':
        marker=b"<summary>Earlier project brief (archived draft; superseded by the final submission above)</summary>\n\n"
        suffix=b"\n\n</details>"
        before, sep, archived=actual.partition(marker)
        if sep and before.endswith(b"<details>\n"):
            if archived.endswith(b"\n"):
                archived=archived[:-1]
            if archived.endswith(suffix):
                original=archived[:-len(suffix)]
                if hashlib.sha256(original).hexdigest()==expected:
                    return True
    raise AssertionError('Original file changed: '+name)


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
    # Use the immutable upstream commit where present, or the recorded manifest
    # for a source archive. Never assume an arbitrary local main is upstream.
    upstream='079deb626afc0cd42212513c89ad7d5dd380a358'
    probe=subprocess.run(['git','cat-file','-e',upstream+'^{commit}'],cwd=ROOT,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    baseline=upstream if probe.returncode==0 else None
    previous=json.loads((OUT/'verification.json').read_text())
    expected_hashes=previous['original_sha256']
    names=list(expected_hashes)
    hashes={}
    readme_archived=False
    for name in names:
        if name=='diabetic_data.csv':
            # Assignment excludes large raw files. Its ignored local copy is
            # checked separately; all original code and documentation stay intact.
            continue
        expected=(hashlib.sha256(subprocess.check_output(['git','show',baseline+':'+name],cwd=ROOT)).hexdigest()
                  if baseline else expected_hashes[name])
        actual=(ROOT/name).read_bytes()
        readme_archived = verify_original_bytes(name, actual, expected) or readme_archived
        hashes[name]=expected
    data_hash=hashlib.sha256(data_path().read_bytes()).hexdigest()
    assert data_hash==EXPECTED_SHA256
    hashes['diabetic_data.csv']=EXPECTED_SHA256  # retain complete source manifest
    receipt={'passed':True,'model_rows_verified':len(m),'cv_rows_verified':len(cv),
             'original_files_verified_unchanged':len(names)-1-int(readme_archived),
             'original_readme_archive_verified':readme_archived,'integrity_baseline':baseline or 'recorded upstream SHA256 manifest',
             'raw_data_sha256':data_hash,'intentional_submission_exclusion':'diabetic_data.csv (large raw file; available through downloader)',
             'upstream_commit':'079deb626afc0cd42212513c89ad7d5dd380a358',
             'original_sha256':hashes,'checks':['metrics recomputed from local predictions',
               'all final and CV custom KKT residuals within threshold',
               'all recorded custom objective paths monotone',
               'original mean baseline reproduced',
               f'{len(names)-1-int(readme_archived)} original non-data files byte-identical',
               'original README content verified inside landing page' if readme_archived else 'original README file verified directly',
               'ignored local raw data matches documented checksum']}
    (OUT/'verification.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({k:v for k,v in receipt.items() if k!='original_sha256'},indent=2))


if __name__=='__main__':
    main()
