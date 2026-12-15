"""Runtime scaling and exploratory grouped raw-variable permutation importance."""
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit
from .analysis import BASE, OUT, ROOT, SEED, fit_checked, load_data, make_model, preprocessor
from .data_access import data_path


def main(runtime_only=False):
    df=load_data(data_path())
    groups=df.patient_nbr.to_numpy()
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(df,groups=groups))
    train,test=df.iloc[tr],df.iloc[te]
    yt,ye=train.time_in_hospital.to_numpy(float),test.time_in_hospital.to_numpy(float)
    prep=preprocessor(BASE)
    xt=sparse.csr_matrix(prep.fit_transform(train[BASE]))
    xe=sparse.csr_matrix(prep.transform(test[BASE]))
    metrics=pd.read_csv(OUT/'model_metrics.csv')
    alphas=metrics[metrics.feature_set=='admission'].set_index('model').alpha.to_dict()
    rng=np.random.default_rng(SEED)
    order=rng.permutation(len(train))
    rows=[]
    for size in [1000,5000,10000,25000,50000]:
        ix=order[:size]
        xs, ys = xt[ix], yt[ix]
        for name in ['custom_l1','sklearn_l2','random_forest']:
            for repeat in range(3):
                model=make_model(name,alphas.get(name))
                start=time.perf_counter()
                fit_checked(model,xs,ys)
                elapsed=time.perf_counter()-start
                rows.append({'n_encounters':size,'model':name,'repeat':repeat+1,
                             'fit_seconds':elapsed,'n_features':xt.shape[1],
                             'n_iter':int(getattr(model,'n_iter_',0)),
                             'converged':bool(getattr(model,'converged_',True))})
        print(f'Runtime benchmark completed n={size}',flush=True)
        pd.DataFrame(rows).to_csv(OUT/'runtime_scaling.csv',index=False)
    if runtime_only:
        return
    # Variable-level permutations act on raw columns before encoding.
    model=fit_checked(make_model('random_forest'),xt,yt)
    baseline=float(mean_absolute_error(ye,model.predict(xe)))
    importance=[]
    for col in BASE:
        for repeat in range(3):
            altered=test[BASE].copy()
            altered[col]=altered[col].to_numpy()[rng.permutation(len(altered))]
            error=float(mean_absolute_error(ye,model.predict(prep.transform(altered))))
            importance.append({'variable':col,'repeat':repeat+1,'baseline_mae':baseline,
                               'permuted_mae':error,'mae_increase':error-baseline})
    pd.DataFrame(importance).to_csv(OUT/'permutation_importance.csv',index=False)
    print('Exploratory admission-feature permutation importance completed.',flush=True)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime-only', action='store_true')
    main(runtime_only=parser.parse_args().runtime_only)
