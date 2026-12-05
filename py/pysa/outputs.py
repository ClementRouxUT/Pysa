"""Automatic result files, as in the original program.

.sao : command file with the optimised values (15 digits)
.sar : optimisation history and report
.sad : table X, experimental values, calculated values, residuals
.sim : table of the full simulation (X and all variables)
"""
from __future__ import annotations

import time

import numpy as np

from .engine import Engine, SimResult
from .sacfile import clean_name


def write_sao(engine: Engine, path: str) -> None:
    engine.sac.write(path, precise=True)


def write_sar(path: str, engine: Engine, history, report: str = "") -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        nl = "\r\n"
        f.write(f"pysa - optimisation history  {time.strftime('%d/%m/%Y %H:%M:%S')}{nl}")
        f.write(f"Model: {engine.model.path}{nl}")
        f.write(f"Command file: {engine.sac.path}{nl}")
        if engine.exp is not None:
            f.write(f"Exp file: {engine.exp.path}{nl}")
        f.write(nl)
        for line in history:
            f.write(line + nl)
        if report:
            f.write(nl + report.replace("\n", nl) + nl)


def write_sad(path: str, engine: Engine, theta=None) -> None:
    res = engine.calc_at_exp(theta)
    sac, exp = engine.sac, engine.exp
    names = [clean_name(sac.init[k].name) for k in sac.observed]
    head = [clean_name(sac.indep_name)]
    head += [f"exp_{n}" for n in names] + [f"calc_{n}" for n in names] + [f"res_{n}" for n in names]
    calc = res.ca[sac.observed].T
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(head) + "\r\n")
        for i, x in enumerate(exp.x):
            vals = [f"{x:.6e}"]
            vals += ["ABSENT" if not np.isfinite(v) else f"{v:.6e}" for v in exp.y[i]]
            vals += [f"{v:.6e}" for v in calc[i]]
            vals += ["" if not np.isfinite(exp.y[i, j]) else f"{calc[i, j] - exp.y[i, j]:.6e}"
                     for j in range(len(names))]
            f.write("\t".join(vals) + "\r\n")


def write_sim(path: str, engine: Engine, res: SimResult) -> None:
    sac = engine.sac
    head = [clean_name(sac.indep_name)] + [clean_name(e.name) for e in sac.init]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(head) + "\r\n")
        for i, x in enumerate(res.x):
            f.write("\t".join([f"{x:.6e}"] + [f"{v:.6e}" for v in res.ca[:, i]]) + "\r\n")
