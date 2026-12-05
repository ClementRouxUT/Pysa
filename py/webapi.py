"""Bridge between the web page (JavaScript) and the pysa core, for Pyodide.

Every call:  api(cmd, payload_json, progress=None) -> result_json
"""
import hashlib
import json
import os
import sys
import tempfile
import time
import traceback

import numpy as np

sys.dont_write_bytecode = True

from pysa.cpp2py import convert as cpp_convert  # noqa: E402
from pysa.engine import Engine, Settings  # noqa: E402
from pysa.expfile import ExpData, read_table  # noqa: E402
from pysa.model import NFLAG, Model  # noqa: E402
from pysa.optimize import FitOptions, Fitter, format_report, jacobian_errors  # noqa: E402
from pysa.outputs import write_sad, write_sar  # noqa: E402
from pysa.sacfile import Entry, SacFile  # noqa: E402

TMP = tempfile.gettempdir()
_models = {}


# ------------------------------------------------------------------ helpers
def _clean(v):
    """numpy -> JSON-friendly lists; non finite numbers -> None."""
    if isinstance(v, np.ndarray):
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return f if np.isfinite(f) else None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _text_file(text, suffix):
    h = hashlib.md5(text.encode("utf-8", "replace")).hexdigest()[:12]
    path = os.path.join(TMP, f"in_{h}{suffix}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def _read_tmp(fn, *args):
    path = os.path.join(TMP, "out_" + str(time.time_ns()))
    fn(path, *args)
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    os.remove(path)
    return txt


def sac_to_json(s):
    ent = lambda e: {"name": e.name, "value": e.value, "flag": e.flag,  # noqa: E731
                     "vmin": e.vmin, "vmax": e.vmax}
    return {"nom_syst": s.nom_syst, "params": [ent(e) for e in s.params],
            "init": [ent(e) for e in s.init], "precision": s.precision,
            "min_f": s.min_f, "integrate_from": s.integrate_from,
            "post_from": s.post_from, "x0": s.x0, "xf": s.xf, "hout": s.hout,
            "h0": s.h0, "tol": s.tol, "observed": list(s.observed),
            "constraints": s.constraints, "indep_name": s.indep_name,
            "extra": list(s.extra)}


def sac_from_json(d):
    ent = lambda e: Entry(str(e["name"]), float(e["value"]), str(e.get("flag", "f")),  # noqa: E731
                          float(e.get("vmin") or 0), float(e.get("vmax") or 0))
    s = SacFile(nom_syst=d.get("nom_syst", "modele"),
                params=[ent(e) for e in d["params"]], init=[ent(e) for e in d["init"]],
                precision=float(d["precision"]), min_f=float(d["min_f"]),
                integrate_from=int(d.get("integrate_from", 0)),
                post_from=int(d.get("post_from", 0)),
                x0=float(d["x0"]), xf=float(d["xf"]), hout=float(d["hout"]),
                h0=float(d["h0"]), tol=float(d["tol"]),
                observed=[int(k) for k in d["observed"]],
                constraints=d.get("constraints", "non"),
                indep_name=d.get("indep_name", "Temps_____"),
                extra=list(d.get("extra", [])))
    return s


def exp_to_json(e):
    return {"x": e.x, "y": e.y, "observed": e.observed}


def exp_from_json(d, observed, weights=None):
    if not d:
        return None
    y = np.array([[np.nan if v is None else v for v in row] for row in d["y"]], float)
    e = ExpData(x=np.array(d["x"], float), y=y, observed=list(observed))
    if e.nobs != len(observed):
        raise ValueError(f"The experimental file has {e.nobs} observed columns, the command "
                         f"file declares {len(observed)} observed variables")
    if weights:
        mode = weights.get("mode")
        if mode == "sigma":
            s = [float(v) for v in weights["sigma"]]
            if len(s) == 1:
                s = s * e.nobs
            if len(s) != e.nobs or min(s) <= 0:
                raise ValueError(f"Weights: give {e.nobs} positive σ values "
                                 f"(one per observed variable) or a single one")
            e.set_sigma(s)
        elif mode == "file" and weights.get("w"):
            w = np.array(weights["w"], float)
            if w.shape != e.y.shape:
                raise ValueError("The weight file does not match the experimental file")
            e.weights = np.nan_to_num(w, nan=0.0)
    return e


def get_model(src):
    h = hashlib.md5(src.encode("utf-8", "replace")).hexdigest()[:16]
    if h not in _models:
        path = os.path.join(TMP, f"sa_user_model_{h}.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        _models[h] = Model.load(path)
    return _models[h]


def settings_from_json(d):
    d = d or {}
    flags = list(d.get("flags", [False] * NFLAG))[:NFLAG]
    flags += [False] * (NFLAG - len(flags))
    ms = d.get("max_step")
    seed = d.get("seed")
    return Settings(method=d.get("solver", "Radau"), c_min=float(d.get("c_min", 1e-10)),
                    max_step=float(ms) if ms not in (None, "", 0) else np.inf,
                    flags=[bool(f) for f in flags], log_error=bool(d.get("log_error")),
                    seed=int(seed) if seed not in (None, "") else None)


def make_engine(p, with_exp=True):
    sac = sac_from_json(p["sac"])
    model = get_model(p["model"])
    exp = exp_from_json(p.get("exp"), sac.observed, p.get("weights")) if with_exp else None
    return Engine(model, sac, exp, settings_from_json(p.get("settings")))


def plot_grid(e):
    g = e.grid()
    if e.exp is not None:
        g = np.union1d(g, e.exp.x[e.exp.x >= e.sac.x0])
    return g


def sim_payload(e, p=None, c0=None):
    """Simulation on the plotting grid and at the experimental points."""
    g = plot_grid(e)
    sim = e.simulate(g, p, c0)
    out = {"x": sim.x, "ca": sim.ca, "nfev": sim.nfev, "messages": sim.messages}
    if e.exp is not None:
        calc = e.simulate(e.exp.x, p, c0)
        out["exp_calc"] = calc.ca[e.sac.observed]
    return out


# ----------------------------------------------------------------- commands
def cmd_parse_sac(p):
    s = SacFile.parse(p["text"])
    if not s.init:
        raise ValueError("This does not look like a command file (.sac): no initial values")
    return {"sac": sac_to_json(s)}


def cmd_sac_text(p):
    s = sac_from_json(p["sac"])
    s.newline = "\r\n"
    return {"text": s.to_text(precise=bool(p.get("precise")))}


def cmd_parse_exp(p):
    path = _text_file(p["text"], ".exp")
    try:
        e = ExpData.read(path, [int(k) for k in p["observed"]])
    finally:
        os.remove(path)
    return {"exp": exp_to_json(e)}


def cmd_parse_weights(p):
    path = _text_file(p["text"], ".saw")
    try:
        arr = read_table(path)
    finally:
        os.remove(path)
    npt, nobs = int(p["npt"]), int(p["nobs"])
    if arr.shape[0] != npt:
        raise ValueError(f"Weight file: {arr.shape[0]} lines, {npt} expected")
    if arr.shape[1] == nobs + 1:
        arr = arr[:, 1:]
    if arr.shape[1] != nobs:
        raise ValueError(f"Weight file: {arr.shape[1]} columns, {nobs} expected")
    return {"w": np.nan_to_num(arr, nan=0.0)}


def cmd_model_info(p):
    m = get_model(p["model"])
    import re
    idx = [int(i) for i in re.findall(r"\bp\[(\d+)\]", p["model"])]
    return {"nom_syst": m.nom_syst, "n_diff": m.n_diff, "first_var": m.first_var,
            "auteur": m.auteur, "flag_text": m.flag_text,
            "has_fappel": m.fappel_fn is not None, "has_jacobian": m.jacobian is not None,
            "n_params_used": (max(idx) + 1) if idx else 0}


def cmd_simulate(p):
    e = make_engine(p)
    t = time.time()
    out = sim_payload(e)
    out["elapsed"] = time.time() - t
    if e.exp is not None:
        out["stats"] = e.statistics()
        out["sad"] = _read_tmp(write_sad, e)
    return out


def cmd_fit(p, progress=None):
    e = make_engine(p)
    o = p.get("options", {})
    opts = FitOptions(method=o.get("method", "lm"), max_fev=int(o.get("max_fev", 20000)),
                      log_params=bool(o.get("log_params")),
                      anneal_maxiter=int(o.get("anneal_maxiter", 200)),
                      seed=int(o["seed"]) if o.get("seed") not in (None, "") else None)
    state = {"t": 0.0}

    def cb(nfev, f, theta, line):
        if progress is None:
            return
        msg = {"nfev": nfev, "f": f, "line": line,
               "theta": None if theta is None else theta}
        now = time.time()
        if theta is not None and now - state["t"] > 1.5:
            state["t"] = now
            try:
                pp, c0 = e.split(theta)
                msg["sim"] = sim_payload(e, pp, c0)
            except Exception:
                pass
        progress(json.dumps(_clean(msg)))

    fitter = Fitter(e, opts, cb)
    res = fitter.run()
    pp, c0 = e.split(res.theta)
    sim = e.simulate(e.exp.x, pp, c0)
    e.apply(res.theta)
    for i, ent in enumerate(e.sac.params):      # parameters as left by fappel
        ent.value = float(sim.p[i])
    res.theta = e.theta0()
    err = jacobian_errors(e, res.theta)
    report = format_report(e, res, err)
    out = sim_payload(e)
    out.update({"sac": sac_to_json(e.sac), "f": res.f, "f0": res.f0, "nfev": res.nfev,
                "message": res.message, "report": report, "history": res.history,
                "stats": e.statistics(),
                "errors": {"names": err["names"], "theta": err["theta"], "se": err["se"],
                           "corr": err["corr"], "sigma": err["sigma"]},
                "sao": e.sac.to_text(precise=True),
                "sar": _read_tmp(write_sar, e, res.history, report),
                "sad": _read_tmp(write_sad, e)})
    return out


def cmd_convert(p):
    py, warnings = cpp_convert(p["text"])
    return {"py": py, "warnings": warnings}


def cmd_synthetic(p):
    e = make_engine(p, with_exp=False)
    n = p.get("points")
    x = np.linspace(e.sac.x0, e.sac.xf, int(n)) if n else e.grid()
    res = e.simulate(x)
    seed = p.get("seed")
    rng = np.random.default_rng(int(seed) if seed not in (None, "") else None)
    y = res.ca[e.sac.observed].T.copy()
    sigma = float(p["sigma"])
    if p.get("relative"):
        y *= 1 + rng.normal(0, sigma, y.shape)
    else:
        y += rng.normal(0, sigma, y.shape)
    absent = float(p.get("absent") or 0)
    if absent > 0:
        mask = rng.random(y.shape) < absent
        mask[0] = False
        y[mask] = np.nan
    lines = []
    for xi, row in zip(x, y):
        lines.append("\t".join([f"{xi:.6e}"] + ["ABSENT" if not np.isfinite(v) else f"{v:.6e}"
                                                for v in row]))
    return {"text": "\r\n".join(lines) + "\r\n"}


COMMANDS = {"parse_sac": cmd_parse_sac, "sac_text": cmd_sac_text, "parse_exp": cmd_parse_exp,
            "parse_weights": cmd_parse_weights, "model_info": cmd_model_info,
            "simulate": cmd_simulate, "fit": cmd_fit, "convert": cmd_convert,
            "synthetic": cmd_synthetic}


def api(cmd, payload, progress=None):
    try:
        p = json.loads(payload) if isinstance(payload, str) else payload
        fn = COMMANDS[cmd]
        out = fn(p, progress) if cmd == "fit" else fn(p)
        return json.dumps(_clean(out))
    except Exception as exc:
        tb = traceback.format_exc()
        # innermost cause, and the deepest line inside the user's model
        inner = exc
        while inner.__cause__ is not None:
            inner = inner.__cause__
        where = ""
        for fr in traceback.extract_tb(inner.__traceback__):
            if "sa_user_model_" in fr.filename:
                where = f"model, line {fr.lineno} in {fr.name}(): {fr.line}"
        msg = f"{inner.__class__.__name__}: {inner}"
        if isinstance(exc, SyntaxError) and "sa_user_model_" in str(exc.filename):
            where = f"model, line {exc.lineno}: {(exc.text or '').strip()}"
            msg = f"{exc.__class__.__name__}: {exc.msg}"
        return json.dumps({"error": msg, "where": where, "trace": tb})
