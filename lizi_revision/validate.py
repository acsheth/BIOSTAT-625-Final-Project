"""Independent numerical checks and structural checks for this revision."""
import json
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.optimize import minimize
from .solver import L1Poisson
from .analysis import FEATURES, NUMERIC, chapter, preprocessor


def main():
    rng = np.random.default_rng(625)
    X = rng.normal(size=(800,5))
    y = rng.poisson(np.exp(.7 + X @ np.array([.25,0,-.3,0,.1]))).astype(float)
    checks = []
    for alpha in [0., .1]:
        custom = L1Poisson(alpha=alpha,max_iter=15000,tol=1e-8).fit(sparse.csr_matrix(X),y)
        # Independent smooth bound-constrained formulation beta = u-v, u,v>=0.
        def objective(t):
            beta, intercept = t[:5]-t[5:10],t[-1]
            eta = X@beta+intercept
            mu=np.exp(eta)
            grad=X.T@(mu-y)/len(y)
            return np.mean(mu-y*eta)+alpha*np.sum(t[:10]),np.r_[grad+alpha,-grad+alpha,np.mean(mu-y)]
        t=np.zeros(11);t[-1]=np.log(y.mean())
        ref=minimize(objective,t,jac=True,method='L-BFGS-B',bounds=[(0,None)]*10+[(None,None)],
                     options={'ftol':1e-14,'gtol':1e-9,'maxiter':10000})
        ref_mu=np.exp(X@(ref.x[:5]-ref.x[5:10])+ref.x[-1])
        max_diff=float(np.max(np.abs(custom.predict(X)-ref_mu)))
        obj_diff=float(abs(custom.objective_-ref.fun))
        monotonic=bool(np.all(np.diff([h['objective'] for h in custom.history_]) <= 1e-10))
        assert custom.converged_ and ref.success and max_diff<1e-4 and obj_diff<1e-8 and monotonic
        checks.append({'test':'independent_scipy_reference','alpha':alpha,'reference_success':bool(ref.success),
                       'custom_converged':custom.converged_,'max_prediction_difference':max_diff,
                       'objective_difference':obj_diff,'kkt_residual':custom.kkt_residual_,
                       'monotone_objective':monotonic,'passed':True})
    intercept=L1Poisson(alpha=1).fit(sparse.csr_matrix(np.zeros((len(y),1))),y)
    assert np.allclose(intercept.predict(np.zeros((len(y),1))), y.mean())
    assert 'discharge_disposition_id' not in FEATURES['admission']
    assert 'admission_type_id' not in NUMERIC and 'admission_source_id' not in NUMERIC
    assert chapter('765')=='perinatal' and chapter('786')=='symptoms'
    # Validation-only category must not enter the fitted encoder.
    import pandas as pd
    prep=preprocessor(['race','number_inpatient'])
    prep.fit(pd.DataFrame({'race':['A','A'],'number_inpatient':[1.,np.nan]}))
    assert list(prep.named_transformers_['cat'].named_steps['encode'].categories_[0])==['A']
    prep.transform(pd.DataFrame({'race':['B'],'number_inpatient':[2.]}))
    checks.extend([{'test':n,'passed':True} for n in ['intercept_only_closed_form','admission_feature_exclusions',
                   'categorical_ids','icd_chapter_boundaries','training_only_encoder']])
    out=Path(__file__).resolve().parent/'outputs'/'validation.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(checks,indent=2))
    print(json.dumps(checks,indent=2))


if __name__=='__main__':
    main()
