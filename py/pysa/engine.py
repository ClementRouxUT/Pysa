"""Simulation engine: links a model, a command file (.sac) and experimental data."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

from .expfile import ExpData
from .model import NFLAG, Calc, Model, SimulationError
from .sacfile import SacFile

BIG = 1e300


@dataclass
class Settings:
    method: str = "Radau"       # ODE solver: Radau, BDF, LSODA (stiff), RK45, DOP853
    c_min: float = 1e-10        # absolute tolerance of the integrator
    max_step: float = np.inf    # maximum integration step
    flags: List[bool] = field(default_factory=lambda: [False] * NFLAG)
    log_error: bool = False     # residual on log(calc) - log(exp)
    relative_error: bool = False  # residual (calc-exp)/exp
    seed: Optional[int] = None  # None: new random sequence; int: identical sequence
    noise: str = "gauss"        # bruit(): 'gauss' or 'uniform'


@dataclass
class SimResult:
    x: np.ndarray
    ca: np.ndarray
    p: np.ndarray               # parameters after fappel (e.g. made positive)
    nfev: int = 0
    messages: List[str] = field(default_factory=list)


class Engine:
    def __init__(self, model: Model, sac: SacFile, exp: Optional[ExpData] = None,
                 settings: Optional[Settings] = None):
        self.model = model
        self.sac = sac
        self.exp = exp
        self.settings = settings or Settings()
        self._rng = None
        self.check()

    # --------------------------------------------------------------- checks
    def check(self) -> List[str]:
        warn = []
        m, s = self.model, self.sac
        if m.first_var + m.n_diff > s.nvar:
            raise ValueError(
                f"The model integrates variables {m.first_var}..{m.first_var + m.n_diff - 1} "
                f"but the command file declares only {s.nvar} variables")
        for k in s.observed:
            if not 0 <= k < s.nvar:
                raise ValueError(f"Observed variable {k} does not exist (0..{s.nvar - 1})")
        if self.exp is not None and self.exp.nobs != len(s.observed):
            raise ValueError("The number of columns of the exp file does not match "
                             "the observed variables of the command file")
        return warn

    def rng(self):
        if self.settings.seed is not None:
            return np.random.default_rng(self.settings.seed)
        if self._rng is None:
            self._rng = np.random.default_rng()
        return self._rng

    # ------------------------------------------------------------ simulation
    def grid(self) -> np.ndarray:
        s = self.sac
        if s.hout <= 0 or s.xf <= s.x0:
            return np.array([s.x0])
        n = int(np.floor((s.xf - s.x0) / s.hout + 1e-9))
        x = s.x0 + s.hout * np.arange(n + 1)
        if x[-1] < s.xf - 1e-12 * abs(s.xf):
            x = np.append(x, s.xf)
        return x

    def simulate(self, x=None, p=None, c0=None, flags=None) -> SimResult:
        s = self.sac
        x = self.grid() if x is None else np.asarray(x, float)
        p = s.p if p is None else p
        c0 = [e.value for e in s.init] if c0 is None else c0
        st = self.settings
        calc = Calc(self.model, p, c0, x, st.flags if flags is None else flags,
                    x0=s.x0, h0=s.h0, tol=s.tol, c_min=st.c_min, method=st.method,
                    max_step=st.max_step, hout=s.hout, xf=s.xf, rng=self.rng(),
                    noise=st.noise)
        self.model.fappel(calc)
        return SimResult(x=x, ca=calc.ca, p=calc.p, nfev=calc.nfev,
                         messages=calc.messages)

    # ----------------------------------------------------- adjustable vector
    def adjustables(self):
        return self.sac.adjustable_entries()

    def theta0(self) -> np.ndarray:
        return np.array([e.value for _, _, e in self.adjustables()], float)

    def names(self) -> List[str]:
        return [("" if k == "p" else "C0 ") + e.label for k, _, e in self.adjustables()]

    def bounds(self):
        lo, hi = [], []
        for _, _, e in self.adjustables():
            if e.bounded:
                lo.append(e.vmin)
                hi.append(e.vmax)
            else:
                lo.append(-np.inf)
                hi.append(np.inf)
        return np.array(lo), np.array(hi)

    def split(self, theta):
        """Full parameter and initial-value vectors for an adjustable vector."""
        p = np.array(self.sac.p, float)
        c0 = np.array([e.value for e in self.sac.init], float)
        for (kind, i, _), v in zip(self.adjustables(), theta):
            if kind == "p":
                p[i] = v
            else:
                c0[i] = v
        return p, c0

    def apply(self, theta, p_after=None) -> None:
        """Store an adjustable vector into the command file."""
        for (kind, i, e), v in zip(self.adjustables(), theta):
            e.value = float(v)
        if p_after is not None:
            for i, e in enumerate(self.sac.params):
                e.value = float(p_after[i])

    # -------------------------------------------------------------- residuals
    def calc_at_exp(self, theta=None, flags=None) -> SimResult:
        if self.exp is None:
            raise ValueError("No experimental file")
        theta = self.theta0() if theta is None else theta
        p, c0 = self.split(theta)
        return self.simulate(self.exp.x, p, c0, flags)

    def residual_vector(self, calc_obs: np.ndarray) -> np.ndarray:
        """calc_obs: (npt, nobs) calculated values at the exp points."""
        e = self.exp
        y = e.y
        st = self.settings
        with np.errstate(all="ignore"):
            if st.log_error:
                r = np.log(np.abs(calc_obs)) - np.log(np.abs(y))
            elif st.relative_error:
                r = (calc_obs - y) / y
            else:
                r = calc_obs - y
        if e.weights is not None:
            r = r * np.sqrt(e.weights)
        valid = np.isfinite(y)
        if e.weights is not None:
            valid &= e.weights > 0
        return r[valid]

    def residuals(self, theta) -> np.ndarray:
        """Weighted residual vector (used by least-squares methods)."""
        try:
            res = self.calc_at_exp(theta)
        except SimulationError:
            return np.full(self.n_points(), 1e150)
        obs = res.ca[self.sac.observed].T
        r = self.residual_vector(obs)
        r[~np.isfinite(r)] = 1e150
        return r

    def objective(self, theta) -> float:
        r = self.residuals(theta)
        with np.errstate(over="ignore"):
            f = float(np.dot(r, r))
        return f if np.isfinite(f) else BIG

    def n_points(self) -> int:
        e = self.exp
        valid = np.isfinite(e.y)
        if e.weights is not None:
            valid &= e.weights > 0
        return int(valid.sum())

    # ------------------------------------------------------------- statistics
    def statistics(self, theta=None) -> dict:
        """Residual error, standard deviation and per-variable figures."""
        res = self.calc_at_exp(theta)
        obs = res.ca[self.sac.observed].T
        r = self.residual_vector(obs)
        f = float(np.dot(r, r))
        n = len(r)
        nadj = len(self.adjustables())
        dof = max(n - nadj, 1)
        out = {"f": f, "n": n, "nadj": nadj, "sigma": float(np.sqrt(f / dof)),
               "per_var": []}
        for j, k in enumerate(self.sac.observed):
            y = self.exp.y[:, j]
            c = obs[:, j]
            ok = np.isfinite(y)
            if not ok.any():
                continue
            d = c[ok] - y[ok]
            amp = np.nanmax(y[ok]) - np.nanmin(y[ok])
            out["per_var"].append({
                "var": k, "name": self.sac.init[k].label, "n": int(ok.sum()),
                "rms": float(np.sqrt(np.mean(d ** 2))),
                "max_dev": float(np.max(np.abs(d))),
                "max_dev_rel_amp": float(np.max(np.abs(d)) / amp) if amp > 0 else np.nan,
            })
        return out
