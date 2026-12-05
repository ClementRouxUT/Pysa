"""Model files and the calculation context.

A model is a plain Python file, the counterpart of the C++ model file (.cpp)
of the original program.  It defines:

    NOM_SYST  = "exemple1"      # model name
    N_DIFF    = 5               # number of differential equations
    FIRST_VAR = 0               # number of the 1st integrated variable
    AUTEUR    = "DL"            # optional
    FLAG_TEXT = {0: "ON : ...", 1: "ON : ..."}   # optional: enables flag[i]

    def eqdiff(x, y, p):        # mandatory: returns dy/dx (list or array)
        ...

    def fappel(s):              # optional: full calculation (see Calc below)
        ...

    def jacobian(x, y, p):      # optional: d(dy)/dy matrix, speeds up stiff solvers
        ...

If fappel is not given, the default one integrates the system (with the
standard meaning of flag[0] = all parameters positive, flag[1] = no
integration).
"""
from __future__ import annotations

import importlib.util
import math
import os
import sys
from typing import Callable, List, Optional

import numpy as np
from scipy.integrate import solve_ivp

NFLAG = 10


class SimulationError(RuntimeError):
    pass


class Model:
    """Wrapper around a loaded model module."""

    def __init__(self, module, path: Optional[str] = None):
        self.module = module
        self.path = path
        if not hasattr(module, "eqdiff"):
            raise ValueError(f"{path}: the model must define eqdiff(x, y, p)")
        self.eqdiff: Callable = module.eqdiff
        self.fappel_fn: Optional[Callable] = getattr(module, "fappel", None)
        self.jacobian: Optional[Callable] = getattr(module, "jacobian", None)
        self.nom_syst: str = getattr(module, "NOM_SYST", "modele")
        self.n_diff: int = int(getattr(module, "N_DIFF"))
        self.first_var: int = int(getattr(module, "FIRST_VAR", 0))
        self.auteur: str = getattr(module, "AUTEUR", "")
        ft = getattr(module, "FLAG_TEXT", {})
        if isinstance(ft, dict):
            self.flag_text = [str(ft.get(i, "")) for i in range(NFLAG)]
        else:
            ft = list(ft) + [""] * NFLAG
            self.flag_text = [str(t or "") for t in ft[:NFLAG]]
        self.version = ""
        if path and os.path.exists(path):
            import time
            self.version = time.strftime("%d/%m/%Y %H:%M:%S",
                                         time.localtime(os.path.getmtime(path)))

    @classmethod
    def load(cls, path: str) -> "Model":
        path = os.path.abspath(path)
        name = "sa_model_" + os.path.splitext(os.path.basename(path))[0].replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load model {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return cls(module, path)

    def fappel(self, s: "Calc") -> None:
        if self.fappel_fn is not None:
            self.fappel_fn(s)
        else:
            default_fappel(s)


def default_fappel(s: "Calc") -> None:
    if s.flag[0]:
        s.p[:] = np.abs(s.p)
    if not s.flag[1]:
        s.integrate()


class Calc:
    """Everything the model's fappel() can see and use.

    Attributes (same names as the global variables of the C++ version):
      p      : parameters (numpy array, may be modified, e.g. made positive)
      ca     : calculated variables, ca[k][i]  (k = variable, i = point)
      ind    : independent variable values (time), ind[i]
      npt    : number of points
      c0     : initial values of the variables
      flag   : list of 10 booleans (switches)
      n_diff, first_var : from the model file
      h0, tol, c_min, hout, x0, xf : integration settings
      rng    : numpy random generator used by bruit()
    Methods:
      integrate(n_diff=None, first_var=None)  -> numerical integration (srkvi)
      bruit(k, d)   -> adds noise of absolute amplitude d to variable k
      par(i, default=0.0)  -> p[i] if it exists, else default
    """

    def __init__(self, model: Model, p, c0, ind, flag, *, x0, h0, tol,
                 c_min=1e-8, method="Radau", max_step=np.inf, hout=None,
                 xf=None, rng=None, noise="gauss"):
        self.model = model
        self.p = np.array(p, dtype=float)
        self.c0 = np.array(c0, dtype=float)
        self.ind = np.asarray(ind, dtype=float)
        self.npt = len(self.ind)
        self.nvar = len(self.c0)
        self.ca = np.tile(self.c0[:, None], (1, self.npt)).astype(float)
        self.flag = list(flag) + [False] * (NFLAG - len(flag))
        self.n_diff = model.n_diff
        self.first_var = model.first_var
        self.x0 = float(x0)
        self.xf = xf
        self.hout = hout
        self.h0 = h0
        self.tol = tol
        self.c_min = c_min
        self.method = method
        self.max_step = max_step
        self.rng = rng if rng is not None else np.random.default_rng()
        self.noise = noise
        self.nfev = 0
        self.messages: List[str] = []

    # ------------------------------------------------------------------ utils
    def par(self, i: int, default: float = 0.0) -> float:
        return float(self.p[i]) if 0 <= i < len(self.p) else default

    def message(self, txt: str) -> None:
        if txt not in self.messages:
            self.messages.append(txt)

    # ------------------------------------------------------------ integration
    def integrate(self, n_diff: Optional[int] = None, first_var: Optional[int] = None,
                  y0=None) -> None:
        """Integrate eqdiff for variables first_var..first_var+n_diff-1 and
        store the result at the points ind[] into ca[]."""
        nd = self.n_diff if n_diff is None else n_diff
        fv = self.first_var if first_var is None else first_var
        if fv + nd > self.nvar:
            raise SimulationError(
                f"N_DIFF={nd} and FIRST_VAR={fv} need {fv + nd} variables, "
                f"the command file declares {self.nvar}")
        y0 = self.c0[fv:fv + nd] if y0 is None else np.asarray(y0, float)
        p = self.p
        eq = self.model.eqdiff

        def fun(t, y):
            self.nfev += 1
            return np.asarray(eq(t, y, p), dtype=float)

        jac = None
        if self.model.jacobian is not None:
            mj = self.model.jacobian

            def jac(t, y):
                return np.asarray(mj(t, y, p), dtype=float)

        t_end = float(self.ind[-1]) if self.npt else self.x0
        if t_end <= self.x0:
            # all requested points at x0 (or before): initial values
            self.ca[fv:fv + nd, :] = y0[:, None]
            return
        # points requested before x0 are given the initial values
        mask = self.ind >= self.x0
        t_eval = self.ind[mask]
        span = t_end - self.x0
        kw = dict(rtol=self.tol, atol=max(self.c_min, 1e-300), method=self.method)
        if self.h0 and 0 < self.h0 < span:
            kw["first_step"] = self.h0
        if self.max_step and np.isfinite(self.max_step) and self.max_step > 0:
            kw["max_step"] = self.max_step
        if jac is not None and self.method in ("Radau", "BDF", "LSODA"):
            kw["jac"] = jac
        try:
            with np.errstate(all="ignore"):
                sol = solve_ivp(fun, (self.x0, t_end), y0, t_eval=t_eval, **kw)
        except Exception as exc:          # model error, overflow, ...
            raise SimulationError(f"Integration error: {exc}") from exc
        if sol.status < 0 or sol.y.shape[1] != len(t_eval):
            raise SimulationError(f"Integration failed: {sol.message}")
        self.ca[fv:fv + nd, ~mask] = y0[:, None]
        self.ca[fv:fv + nd, mask] = sol.y

    # ------------------------------------------------------------------ noise
    def bruit(self, k: int, d: float) -> None:
        """Add noise of absolute amplitude d to variable k.
        noise='gauss': normal noise with standard deviation d (default)
        noise='uniform': uniform noise in [-d, +d]."""
        if not (0 <= k < self.nvar) or not d:
            return
        if self.noise == "uniform":
            self.ca[k] += self.rng.uniform(-d, d, self.npt)
        else:
            self.ca[k] += self.rng.normal(0.0, d, self.npt)


# math helpers available to model files (from pysa.model import *)
exp = np.exp
log = np.log
log10 = np.log10
sqrt = np.sqrt
fabs = np.abs
pow = np.power  # noqa: A001
sin, cos, tan = np.sin, np.cos, np.tan
M_PI = math.pi
