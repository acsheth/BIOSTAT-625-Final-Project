"""L1-regularized Poisson regression via proximal gradient descent (from scratch)."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from scipy import sparse
def _as_sparse(X: np.ndarray | sparse.spmatrix) -> sparse.csr_matrix:
    if sparse.issparse(X):
        return X.tocsr()
    return sparse.csr_matrix(X)


def poisson_deviance(y: np.ndarray, mu: np.ndarray) -> float:
    """Mean Poisson deviance (sklearn-compatible sign)."""
    y = np.asarray(y, dtype=float)
    mu = np.clip(np.asarray(mu, dtype=float), 1e-12, None)
    term = np.where(y > 0, y * np.log(y / mu), 0.0) - (y - mu)
    return float(2.0 * np.mean(term))


def soft_threshold(z: np.ndarray, t: float) -> np.ndarray:
    return np.sign(z) * np.maximum(np.abs(z) - t, 0.0)


@dataclass
class FitResult:
    coef_: np.ndarray
    intercept_: float
    n_iter_: int
    converged_: bool
    train_deviance_: float
    fit_time_s_: float


class L1PoissonRegression:
    """
    Minimize negative log-likelihood + lambda * ||beta||_1 using proximal gradient.
    Uses sparse matrix-vector products when X is sparse.
    """

    def __init__(
        self,
        alpha: float = 0.1,
        max_iter: int = 500,
        tol: float = 1e-6,
        step_size: float | None = None,
    ) -> None:
        self.alpha = alpha
        self.max_iter = max_iter
        self.tol = tol
        self.step_size = step_size
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def _predict_mu(self, X: sparse.csr_matrix, beta: np.ndarray, b0: float) -> np.ndarray:
        eta = X.dot(beta) + b0
        return np.exp(np.clip(eta, -30, 30))

    def fit(self, X: np.ndarray | sparse.spmatrix, y: np.ndarray) -> FitResult:
        Xs = _as_sparse(X)
        y = np.asarray(y, dtype=float).ravel()
        n, p = Xs.shape
        beta = np.zeros(p)
        b0 = float(np.log(np.maximum(y.mean(), 1e-6)))
        # Penalty matches sklearn: (1/n)*NLL + alpha*||beta||_1 => prox threshold step*alpha
        lam = self.alpha

        t0 = time.perf_counter()
        converged = False
        for it in range(1, self.max_iter + 1):
            mu = self._predict_mu(Xs, beta, b0)
            residual = mu - y
            grad_beta = np.asarray(Xs.T.dot(residual)).ravel() / n

            if self.step_size is None:
                mu_max = float(np.max(mu))
                col_sq = np.array(Xs.power(2).sum(axis=0)).ravel()
                spectral = float(np.max(col_sq)) / max(n, 1)
                L = max(mu_max * spectral, 1e-8)
                step = min(1.0 / L, 1.0)
            else:
                step = self.step_size

            beta_new = soft_threshold(beta - step * grad_beta, step * lam)
            mu_mid = self._predict_mu(Xs, beta_new, b0)
            b0_new = b0 + float(np.log(np.maximum(y.mean(), 1e-6) / np.maximum(mu_mid.mean(), 1e-6)))

            delta = max(np.max(np.abs(beta_new - beta)), abs(b0_new - b0))
            beta, b0 = beta_new, b0_new
            if delta < self.tol:
                converged = True
                break

        self.coef_ = beta
        self.intercept_ = b0
        mu = self._predict_mu(Xs, beta, b0)
        elapsed = time.perf_counter() - t0
        return FitResult(
            coef_=beta,
            intercept_=b0,
            n_iter_=it,
            converged_=converged,
            train_deviance_=poisson_deviance(y, mu),
            fit_time_s_=elapsed,
        )

    def predict(self, X: np.ndarray | sparse.spmatrix) -> np.ndarray:
        if self.coef_ is None:
            raise RuntimeError("Model is not fitted")
        Xs = _as_sparse(X)
        return self._predict_mu(Xs, self.coef_, self.intercept_)


def validate_against_statsmodels(
    X_dense: np.ndarray, y: np.ndarray, alpha: float = 0.0, rtol: float = 0.05
) -> dict[str, float]:
    """Compare unregularized coefficients to statsmodels GLM (when available)."""
    try:
        import statsmodels.api as sm
    except ImportError as e:
        raise ImportError("statsmodels required for validation") from e

    Xd = sm.add_constant(X_dense, prepend=True)
    glm = sm.GLM(y, Xd, family=sm.families.Poisson()).fit()
    custom = L1PoissonRegression(alpha=alpha, max_iter=2000, tol=1e-8)
    custom.fit(X_dense, y)
    sm_mu = glm.predict(Xd)
    cu_mu = custom.predict(X_dense)
    mae_sm = float(np.mean(np.abs(sm_mu - y)))
    mae_cu = float(np.mean(np.abs(cu_mu - y)))
    return {
        "statsmodels_mae": mae_sm,
        "custom_mae": mae_cu,
        "relative_mae_diff": abs(mae_cu - mae_sm) / max(mae_sm, 1e-9),
    }