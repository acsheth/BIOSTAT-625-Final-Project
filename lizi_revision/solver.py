"""Extend Aayush's original proximal-gradient L1 Poisson implementation.

Reuse the original sparse conversion and soft-threshold helpers. Add
backtracking, acceleration, and explicit KKT diagnostics in this separate module.

Objective: mean(exp(X beta + intercept) - y * (X beta + intercept))
           + alpha * sum(abs(beta)). Intercept is not penalized.
No coefficient or predictor clipping is used in the objective/gradient.
"""
from __future__ import annotations
import numpy as np
from scipy import sparse
from src.models.l1_poisson import _as_sparse, soft_threshold


class L1Poisson:
    def __init__(self, alpha=0.001, max_iter=10000, tol=1e-4):
        self.alpha, self.max_iter, self.tol = alpha, max_iter, tol

    def fit(self, X, y):
        X = _as_sparse(X)
        y = np.asarray(y, dtype=float).ravel()
        n, p = X.shape
        if n == 0 or p == 0 or len(y) != n:
            raise ValueError('X and y must have matching nonempty dimensions')
        if not np.all(np.isfinite(X.data)) or not np.all(np.isfinite(y)) or np.any(y < 0) or y.mean() <= 0:
            raise ValueError('Require finite X, nonnegative finite y and a positive mean response')
        if self.alpha < 0 or self.max_iter < 1 or self.tol <= 0:
            raise ValueError('Require alpha >= 0, max_iter >= 1 and tol > 0')
        theta = np.zeros(p + 1)
        theta[-1] = np.log(y.mean())

        def smooth(t):
            eta = X @ t[:-1] + t[-1]
            if np.max(eta) > 50:
                return np.inf, None
            mu = np.exp(eta)
            residual = mu - y
            g = np.r_[np.asarray(X.T @ residual).ravel() / n, residual.mean()]
            return float(np.mean(mu - y * eta)), g

        def kkt(t, g):
            active = np.abs(t[:-1]) > 1e-12
            r = np.maximum(np.abs(g[:-1]) - self.alpha, 0)
            r[active] = np.abs(g[:-1][active] + self.alpha * np.sign(t[:-1][active]))
            return float(max(r.max(initial=0), abs(g[-1])))

        extrapolated = theta.copy()
        momentum = 1.0
        previous_objective = np.inf
        step = 1.0
        self.history_ = []
        self.converged_ = False
        for iteration in range(1, self.max_iter + 1):
            f, g = smooth(extrapolated)
            if g is None:
                extrapolated = theta.copy()
                momentum = 1.0
                f, g = smooth(extrapolated)
            for _ in range(80):
                candidate = extrapolated - step * g
                candidate[:-1] = soft_threshold(candidate[:-1], step * self.alpha)
                delta = candidate - extrapolated
                f_new, g_new = smooth(candidate)
                bound = f + g @ delta + (delta @ delta) / (2 * step)
                if np.isfinite(f_new) and f_new <= bound + 1e-12:
                    break
                step *= 0.5
            else:
                raise RuntimeError('Backtracking failed')
            stationarity = kkt(candidate, g_new)
            objective = f_new + self.alpha * np.abs(candidate[:-1]).sum()
            if objective > previous_objective + 1e-11:
                # Monotone restart: discard extrapolation and take a plain step.
                extrapolated = theta.copy()
                momentum = 1.0
                continue
            self.history_.append({'iteration': iteration, 'objective': float(objective),
                                  'kkt_residual': stationarity, 'step': float(step)})
            next_momentum = (1 + np.sqrt(1 + 4 * momentum**2)) / 2
            extrapolated = candidate + (momentum - 1) / next_momentum * (candidate - theta)
            theta = candidate
            momentum = next_momentum
            previous_objective = objective
            step = min(step * 1.05, 10)
            if stationarity <= self.tol:
                self.converged_ = True
                break
        final_loss, final_gradient = smooth(theta)
        objective = final_loss + self.alpha * np.abs(theta[:-1]).sum()
        stationarity = kkt(theta, final_gradient)
        self.coef_, self.intercept_ = theta[:-1], float(theta[-1])
        self.n_iter_, self.kkt_residual_, self.objective_ = iteration, stationarity, float(objective)
        return self

    def predict(self, X):
        return np.exp(X @ self.coef_ + self.intercept_)
