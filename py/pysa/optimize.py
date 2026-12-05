"""Parameter adjustment (optimisation) and error estimation.

Methods
  rosenbrock : Rosenbrock rotating-coordinates method with bounds (the default
               method of the original Sa program, "Rosenbrock/Powell avec bornes")
  powell     : Powell conjugate directions (scipy), with bounds
  simplex    : Nelder-Mead simplex (scipy), with bounds
  lm         : Levenberg-Marquardt / trust-region least squares (scipy),
               with bounds - usually the fastest for kinetic fits
  recuit     : simulated annealing ("Recuit simulé", scipy dual_annealing);
               needs finite min and max for every adjustable quantity

Stopping criteria (from the command file)
  Précision : relative variation of the error considered as "no more change"
  Min_f()   : objective reached when the error f < Min_f
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

import numpy as np
from scipy import optimize as so

from .engine import BIG, Engine

METHODS = {
    "rosenbrock": "Rosenbrock (bounds)",
    "powell": "Powell (bounds)",
    "simplex": "Nelder-Mead simplex",
    "lm": "Levenberg-Marquardt (least squares)",
    "recuit": "Simulated annealing (Recuit simulé)",
}


class _Stop(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass
class FitOptions:
    method: str = "lm"
    precision: Optional[float] = None    # default: from .sac
    min_f: Optional[float] = None        # default: from .sac
    max_fev: int = 20000
    log_params: bool = False   # optimise log(p) for strictly positive quantities
    step: float = 0.1          # Rosenbrock initial relative step
    anneal_maxiter: int = 200  # simulated annealing: number of global iterations
    anneal_temp: float = 5230.0
    seed: Optional[int] = None


@dataclass
class FitResult:
    theta: np.ndarray
    f: float
    f0: float
    nfev: int
    message: str
    names: List[str]
    history: List[str] = field(default_factory=list)
    errors: Optional[dict] = None
    elapsed: float = 0.0


class Fitter:
    def __init__(self, engine: Engine, options: Optional[FitOptions] = None,
                 callback: Optional[Callable] = None,
                 stop_event: Optional[threading.Event] = None):
        self.e = engine
        self.o = options or FitOptions()
        self.callback = callback          # callback(nfev, f_best, theta_best, line)
        self.stop_event = stop_event or threading.Event()
        self.nfev = 0
        self.best_f = np.inf
        self.best_theta = None
        self.history: List[str] = []
        self._last_report = 0.0

    # ---------------------------------------------------------- transforms
    def _setup_transform(self, theta0):
        lo, hi = self.e.bounds()
        self.lo, self.hi = lo, hi
        use_log = np.zeros(len(theta0), bool)
        if self.o.log_params:
            use_log = (theta0 > 0) & ((lo > 0) | ~np.isfinite(lo))
        self.use_log = use_log

    def to_u(self, theta):
        u = np.array(theta, float)
        u[self.use_log] = np.log(u[self.use_log])
        return u

    def to_theta(self, u):
        t = np.array(u, float)
        t[self.use_log] = np.exp(np.clip(t[self.use_log], -700, 700))
        return t

    def u_bounds(self):
        lo, hi = self.lo.copy(), self.hi.copy()
        with np.errstate(divide="ignore"):
            lo[self.use_log] = np.where(self.lo[self.use_log] > 0,
                                        np.log(np.maximum(self.lo[self.use_log], 1e-300)),
                                        -np.inf)
            hi[self.use_log] = np.log(self.hi[self.use_log])
        return lo, hi

    # ------------------------------------------------------------ objective
    def _check(self):
        if self.stop_event.is_set():
            raise _Stop("Calculation interrupted by the user")
        if self.nfev >= self.o.max_fev:
            raise _Stop(f"Limited by the maximum number of function calls ({self.o.max_fev})")

    def _record(self, theta, f):
        self.nfev += 1
        if f < self.best_f:
            self.best_f = f
            self.best_theta = np.array(theta, float)
        now = time.time()
        if self.callback and (now - self._last_report > 0.2 or self.nfev == 1):
            self._last_report = now
            self.callback(self.nfev, self.best_f, self.best_theta, None)
        if self.best_f < self.min_f:
            raise _Stop(f"Objective reached: f(x[]) < {self.min_f:.3e}")

    def f_u(self, u):
        self._check()
        theta = self.to_theta(u)
        if np.any(theta < self.lo) or np.any(theta > self.hi):
            f = BIG
        else:
            f = self.e.objective(theta)
        self._record(theta, f)
        return f

    def r_u(self, u):
        self._check()
        theta = self.to_theta(u)
        r = self.e.residuals(theta)
        with np.errstate(over="ignore"):
            f = float(np.dot(r, r))
        self._record(theta, f if np.isfinite(f) else BIG)
        return r

    def log(self, line: str):
        self.history.append(line)
        if self.callback:
            self.callback(self.nfev, self.best_f, self.best_theta, line)

    # ------------------------------------------------------------------ run
    def run(self) -> FitResult:
        t_start = time.time()
        e, o = self.e, self.o
        if e.exp is None:
            raise ValueError("No experimental file: nothing to adjust")
        theta0 = e.theta0()
        if len(theta0) == 0:
            raise ValueError("No adjustable parameter (flag 'a') in the command file")
        self.precision = o.precision if o.precision is not None else e.sac.precision
        self.min_f = o.min_f if o.min_f is not None else e.sac.min_f
        self._setup_transform(theta0)
        lo, hi = self.lo, self.hi
        if np.any(theta0 < lo) or np.any(theta0 > hi):
            theta0 = np.clip(theta0, lo, hi)
            self.log("Starting values outside their bounds were moved onto the bounds")
        f0 = e.objective(theta0)
        self.best_f, self.best_theta = f0, theta0.copy()
        names = e.names()
        self.log(f"Optimisation: {METHODS.get(o.method, o.method)}")
        self.log(f"{len(theta0)} adjustables, {e.n_points()} experimental points")
        self.log(f"Initial error: {f0:.4e}")
        msg = ""
        u0 = self.to_u(theta0)
        try:
            if o.method == "rosenbrock":
                msg = self._rosenbrock(u0)
            elif o.method == "powell":
                msg = self._scipy_min(u0, "Powell")
            elif o.method == "simplex":
                msg = self._scipy_min(u0, "Nelder-Mead")
            elif o.method == "lm":
                msg = self._lm(u0)
            elif o.method == "recuit":
                msg = self._anneal(u0)
            else:
                raise ValueError(f"Unknown method {o.method}")
        except _Stop as s:
            msg = s.reason
        theta = self.best_theta
        f = self.best_f
        self.log(msg)
        self.log(f"Residual error: {f:.6e}   ({self.nfev} function calls)")
        res = FitResult(theta=theta, f=f, f0=f0, nfev=self.nfev, message=msg,
                        names=names, history=self.history,
                        elapsed=time.time() - t_start)
        return res

    # -------------------------------------------------------- Rosenbrock
    def _rosenbrock(self, u0):
        """Rosenbrock (1960) rotating coordinates, bounds handled as failures."""
        n = len(u0)
        alpha, beta = 3.0, -0.5
        prec = self.precision
        lo_u, hi_u = self.u_bounds()
        scale = np.where(self.use_log, 1.0, np.abs(u0))
        rng_b = np.where(np.isfinite(hi_u - lo_u), hi_u - lo_u, 0.0)
        scale = np.where(scale > 0, scale, np.where(rng_b > 0, rng_b, 1.0))
        x = u0.copy()
        fx = self.f_u(x)
        D = np.eye(n)                     # directions in scaled space
        d0 = np.full(n, self.o.step)
        d = d0.copy()
        cycle = 0
        n_flat = 0
        while True:
            cycle += 1
            lam = np.zeros(n)
            succ = np.zeros(n, bool)
            fail = np.zeros(n, bool)
            f_start = fx
            inner = 0
            while not np.all(succ & fail):
                inner += 1
                for i in range(n):
                    y = x + d[i] * D[i] * scale
                    if np.any(y < lo_u) or np.any(y > hi_u):
                        fy = np.inf
                    else:
                        fy = self.f_u(y)
                    if fy <= fx:
                        x, fx = y, fy
                        lam[i] += d[i]
                        d[i] *= alpha
                        succ[i] = True
                    else:
                        d[i] *= beta
                        fail[i] = True
                # all steps negligible: x no longer changes
                if np.all(np.abs(d) < 1e-12):
                    return "Calculation stopped because x[] no longer changes"
                if inner > 200:
                    break
            rel = abs(f_start - fx) / max(abs(f_start), 1e-300)
            self.log(f"Cycle {cycle}, {self.nfev} function calls, error = {fx:.6e}")
            n_flat = n_flat + 1 if rel < prec else 0
            if n_flat >= 2:
                return "Calculation stopped because f(x[]) no longer changes"
            # new directions (Gram-Schmidt on cumulated displacements)
            A = np.zeros((n, n))
            for i in range(n):
                A[i] = (lam[i:, None] * D[i:]).sum(axis=0)
            newD = np.zeros((n, n))
            ok = True
            for i in range(n):
                b = A[i].copy()
                for j in range(i):
                    b -= np.dot(A[i], newD[j]) * newD[j]
                nb = np.linalg.norm(b)
                if nb < 1e-14:
                    ok = False
                    break
                newD[i] = b / nb
            if ok:
                D = newD
            # next stage starts from the step lengths reached (Palmer)
            d = np.clip(np.abs(d), 1e-10, d0)

    # ---------------------------------------------------------- scipy local
    def _scipy_min(self, u0, method):
        lo_u, hi_u = self.u_bounds()
        bounds = None
        if np.any(np.isfinite(lo_u)) or np.any(np.isfinite(hi_u)):
            bounds = so.Bounds(lo_u, hi_u)
        tol = self.precision * 1e-2
        opts = {"maxfev": self.o.max_fev}
        if method == "Powell":
            opts.update(xtol=tol, ftol=tol)
        else:
            opts.update(xatol=tol, fatol=0.0, adaptive=len(u0) > 3)
            # initial simplex with relative steps
            n = len(u0)
            sim = np.tile(u0, (n + 1, 1))
            for i in range(n):
                h = self.o.step * (abs(u0[i]) if (u0[i] != 0 and not self.use_log[i]) else 1.0)
                sim[i + 1, i] += h
            opts["initial_simplex"] = sim
        it = [0]

        def cb(xk, *a):
            it[0] += 1
            self.log(f"iteration {it[0]}, {self.nfev} function calls, error = {self.best_f:.6e}")

        r = so.minimize(self.f_u, u0, method=method, bounds=bounds, options=opts,
                        callback=cb)
        return r.message if isinstance(r.message, str) else str(r.message)

    # ------------------------------------------------------------------- LM
    def _lm(self, u0):
        lo_u, hi_u = self.u_bounds()
        tol = max(min(self.precision * 1e-3, 1e-4), 1e-12)
        x_scale = np.where(self.use_log, 1.0, np.where(u0 != 0, np.abs(u0), 1.0))
        r = so.least_squares(self.r_u, u0, bounds=(lo_u, hi_u), method="trf",
                             x_scale=x_scale, ftol=tol, xtol=tol, gtol=tol,
                             max_nfev=self.o.max_fev, diff_step=1e-6)
        return r.message

    # ---------------------------------------------------- simulated annealing
    def _anneal(self, u0):
        lo_u, hi_u = self.u_bounds()
        if not (np.all(np.isfinite(lo_u)) and np.all(np.isfinite(hi_u))):
            bad = [n for n, a, b in zip(self.e.names(), lo_u, hi_u)
                   if not (np.isfinite(a) and np.isfinite(b))]
            raise ValueError("Simulated annealing needs min < max for every adjustable "
                             "quantity. Missing bounds: " + ", ".join(bad))
        it = [0]

        def cb(x, f, context):
            it[0] += 1
            self.log(f"Temperature step {it[0]}, {self.nfev} calls, error = {self.best_f:.6e}")
            return False

        x0 = np.clip(u0, lo_u, hi_u)
        r = so.dual_annealing(self.f_u, bounds=list(zip(lo_u, hi_u)), x0=x0,
                              maxiter=self.o.anneal_maxiter,
                              initial_temp=self.o.anneal_temp,
                              maxfun=self.o.max_fev, seed=self.o.seed,
                              callback=cb)
        msg = r.message[0] if isinstance(r.message, (list, tuple)) else str(r.message)
        return "Simulated annealing: " + msg


# ------------------------------------------------------------ error analysis
def jacobian_errors(engine: Engine, theta, rel_step: float = 1e-5) -> dict:
    """Standard errors from the Jacobian of the residuals (jacob_err).

    cov = s^2 (J^T J)^-1  with  s^2 = f / (n - nadj)
    Also returns the correlation matrix and the sensitivities
    [delta(error)/delta(p[i])] . |p[i]|.
    """
    theta = np.asarray(theta, float)
    r0 = engine.residuals(theta)
    f0 = float(r0 @ r0)
    n, m = len(r0), len(theta)
    J = np.zeros((n, m))
    sens = np.zeros(m)
    lo, hi = engine.bounds()
    for j in range(m):
        h = rel_step * max(abs(theta[j]), 1e-12)
        if theta[j] == 0:
            h = rel_step
        t1 = theta.copy()
        if t1[j] + h > hi[j]:
            h = -h
        t1[j] += h
        r1 = engine.residuals(t1)
        J[:, j] = (r1 - r0) / h
        sens[j] = (float(r1 @ r1) - f0) / h * abs(theta[j])
    dof = max(n - m, 1)
    s2 = f0 / dof
    names = engine.names()
    # Work with relative sensitivities d(res)/d(ln p) = J * |p|, so that the
    # diagnosis does not depend on the units / magnitudes of the parameters.
    scale = np.where(theta != 0, np.abs(theta), 1.0)
    Jr = J * scale
    colnorm = np.linalg.norm(Jr, axis=0)
    no_effect = colnorm <= 1e-10 * max(colnorm.max(), 1e-300) if m else np.zeros(0, bool)
    U, sv, Vt = np.linalg.svd(Jr, full_matrices=False) if m else (None, np.zeros(0), np.zeros((0, 0)))
    tol = sv.max() * max(n, m) * 1e-13 if m and sv.max() > 0 else 0.0
    inv_sv2 = np.where(sv > tol, 1.0 / np.where(sv > tol, sv, 1.0) ** 2, np.inf)
    with np.errstate(all="ignore"):
        if np.all(np.isfinite(inv_sv2)):
            cov_r = (Vt.T * inv_sv2) @ Vt * s2
        else:                       # rank deficient: infinite variance along the null space
            ok = np.isfinite(inv_sv2)
            cov_r = (Vt[ok].T * inv_sv2[ok]) @ Vt[ok] * s2
            null = Vt[~ok]
            touched = (np.abs(null) > 1e-6).any(axis=0)
            cov_r[touched, :] = np.nan
            cov_r[:, touched] = np.nan
            cov_r[touched, touched] = np.inf
        cov = cov_r * np.outer(scale, scale)
        se = np.sqrt(np.abs(np.diag(cov)))
        se[no_effect] = np.inf
        corr = cov / np.outer(se, se)
        np.fill_diagonal(corr, 1.0)
        rel = se / np.abs(theta)
        rel[(theta == 0) & ~np.isfinite(se)] = np.inf
    cond = float(sv.max() / sv.min()) if m and sv.min() > 0 else np.inf
    singular = bool(not np.isfinite(cond))
    # ---- diagnosis, in plain words
    issues = []
    for i in np.where(no_effect)[0]:
        issues.append(f"{names[i]}: no effect on the observed variables")
    pairs = []
    for i in range(m):
        for j in range(i + 1, m):
            r = corr[i, j]
            if np.isfinite(r) and abs(r) > 0.995 and not (no_effect[i] or no_effect[j]):
                pairs.append((i, j, r))
    for i, j, r in pairs:
        issues.append(f"{names[i]} and {names[j]} strongly correlated (r = {r:.4f})")
    # poorly determined combination: smallest singular direction
    if m > 1 and np.isfinite(cond) and cond > 1e6 or (m > 1 and not np.isfinite(cond)
                                                       and not no_effect.all()):
        v = Vt[-1]
        big = [names[i] for i in np.argsort(-np.abs(v)) if abs(v[i]) > 0.25 and not no_effect[i]]
        if len(big) >= 2 and not (len(big) == 2 and pairs):
            issues.append("only a combination of " + ", ".join(big) + " is determined")
    for i in range(m):
        if not no_effect[i] and (not np.isfinite(rel[i]) or rel[i] > 1.0):
            issues.append(f"{names[i]}: relative error > 100 % (poorly determined)")
    return {"theta": theta, "se": se, "rel": rel, "corr": corr, "cov": cov,
            "sigma": float(np.sqrt(s2)), "f": f0, "n": n, "dof": dof,
            "sensitivity": sens, "cond": cond, "singular": singular,
            "issues": issues, "names": names}


def format_report(engine: Engine, res: FitResult, err: Optional[dict]) -> str:
    lines = []
    lines.append(f"Initial error : {res.f0:.6e}")
    lines.append(f"Final error   : {res.f:.6e}")
    lines.append(f"Function calls: {res.nfev}   ({res.elapsed:.1f} s)")
    lines.append(f"Stop          : {res.message}")
    lines.append("")
    if err is not None:
        lines.append(f"Standard deviation of residuals (sigma): {err['sigma']:.4e}"
                     f"   n = {err['n']}, degrees of freedom = {err['dof']}")
        lines.append("")
        lines.append(f"{'#':>3}  {'Adjustable':<16}{'Value':>16}{'Std. error':>14}"
                     f"{'Rel.':>9}{'Sensitivity':>14}")
        for i, nm in enumerate(err["names"]):
            rel = err["rel"][i]
            rel_s = (f"{100 * rel:7.2f}%" if rel < 100 else "  >1e4 %") if np.isfinite(rel) else "    ∞   "
            lines.append(f"{i:>3}  {nm:<16}{err['theta'][i]:>16.6e}{err['se'][i]:>14.4e}"
                         f"{rel_s:>9}{err['sensitivity'][i]:>14.4e}")
        m = len(err["names"])
        if m > 1:
            lines.append("")
            lines.append("Correlation matrix:")
            lines.append("     " + "".join(f"{i:>8}" for i in range(m)))
            for i in range(m):
                lines.append(f"{i:>4} " + "".join(
                    f"{err['corr'][i, j]:>8.3f}" for j in range(m)))
        if err.get("issues"):
            lines.append("")
            lines.append("Warning: some adjustables are not determined by the data:")
            for it in err["issues"]:
                lines.append("  - " + it)
            lines.append("Remedy: fix (f) some of them, adjust a combination instead, "
                         "or add data that separates their effects.")
    return "\n".join(lines)
