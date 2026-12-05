"""Reading and writing of Sa command files (.sac / .sao).

The format is the one used by the original C++ program:

    Nom_syst:	exemple1
    paramètres_du_système:	5
    kd1_______	1.0000e+02	f	0.0e+00	0.0e+00
    ...
    Précision:	1.00e-02
    Min_f():	1.00e-06
    Nombre_de_variables:	5
    intégrer_à_partir_de:	0
    post_à_partir_de:	3
    Valeurs_initiales:
    S02_______	2.0000e+00	f	1.0e-01	1.5e+00
    ...
    x0:		0.00e+00
    xf:		1.00e+04
    hout:		1.00e+02
    h0:		1.00e+01
    tol:		5.00e-03
    variables_observées:	3
    liste_de_leurs_numéros:  2  3  4
    Contraintes:	non
    Var_indep:	Temps_____

Each parameter / initial-value line is: name value flag min max, where flag is
'a' (ajustable = adjustable) or 'f' (fixe = fixed).  min = max = 0 means
"no bounds".  Lines that are not recognised are kept verbatim and written back.
"""
from __future__ import annotations

import copy
import os

import unicodedata
from dataclasses import dataclass, field
from typing import List, Optional


def _norm(key: str) -> str:
    """Normalise a keyword: strip accents, lower case, drop trailing ':'."""
    k = unicodedata.normalize("NFKD", key)
    k = "".join(c for c in k if not unicodedata.combining(c))
    k = k.lower().strip().rstrip(":").strip()
    # bytes mangled by a wrong code page (e.g. 'Ã©') -> drop non ascii
    k = "".join(c for c in k if ord(c) < 128)
    return k


def _num(s: str) -> float:
    return float(s.replace(",", ".").replace("D", "e").replace("d", "e"))


def pad_name(name: str, width: int = 10) -> str:
    """Names are written without spaces, padded with '_' (as Sa does)."""
    name = name.strip().replace(" ", "_")
    return name + "_" * max(0, width - len(name))


def clean_name(name: str) -> str:
    """Display form of a name: trailing underscores removed."""
    n = name.rstrip("_")
    return n if n else name


@dataclass
class Entry:
    """A parameter or an initial value."""
    name: str
    value: float
    flag: str = "f"          # 'a' adjustable, 'f' fixed
    vmin: float = 0.0
    vmax: float = 0.0

    @property
    def adjustable(self) -> bool:
        return self.flag.lower() == "a"

    @property
    def bounded(self) -> bool:
        return self.vmax > self.vmin

    @property
    def label(self) -> str:
        return clean_name(self.name)


@dataclass
class SacFile:
    nom_syst: str = "modele"
    params: List[Entry] = field(default_factory=list)
    precision: float = 1e-2
    min_f: float = 1e-6
    integrate_from: int = 0
    post_from: int = 0
    init: List[Entry] = field(default_factory=list)
    x0: float = 0.0
    xf: float = 1.0
    hout: float = 0.1
    h0: float = 1e-3
    tol: float = 1e-3
    observed: List[int] = field(default_factory=list)
    constraints: str = "non"
    indep_name: str = "Temps_____"
    extra: List[str] = field(default_factory=list)   # unknown lines, kept
    # file properties, to write back identically
    path: Optional[str] = None
    encoding: str = "utf-8"
    newline: str = "\r\n"

    # ------------------------------------------------------------------ props
    @property
    def np(self) -> int:
        return len(self.params)

    @property
    def nvar(self) -> int:
        return len(self.init)

    @property
    def p(self):
        return [e.value for e in self.params]

    def copy(self) -> "SacFile":
        return copy.deepcopy(self)

    # ------------------------------------------------------------------- read
    @classmethod
    def read(cls, path: str) -> "SacFile":
        raw = open(path, "rb").read()
        enc = "utf-8"
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            enc = "cp1252"
            text = raw.decode("cp1252", errors="replace")
        if text.startswith("﻿"):
            text = text[1:]
        newline = "\r\n" if "\r\n" in text else "\n"
        sac = cls.parse(text)
        sac.path = os.path.abspath(path)
        sac.encoding = enc
        sac.newline = newline
        return sac

    @classmethod
    def parse(cls, text: str) -> "SacFile":
        sac = cls()
        lines = [l.rstrip() for l in text.splitlines()]
        i = 0
        n = len(lines)

        def entry(line: str) -> Entry:
            t = line.split()
            if len(t) < 2:
                raise ValueError(f"Invalid parameter line: {line!r}")
            name = t[0]
            value = _num(t[1])
            flag = t[2] if len(t) > 2 else "f"
            vmin = _num(t[3]) if len(t) > 3 else 0.0
            vmax = _num(t[4]) if len(t) > 4 else 0.0
            return Entry(name, value, flag, vmin, vmax)

        while i < n:
            line = lines[i]
            i += 1
            if not line.strip():
                continue
            if ":" not in line:
                sac.extra.append(line)
                continue
            key, _, rest = line.partition(":")
            k = _norm(key)
            rest = rest.strip()
            if k == "nom_syst":
                sac.nom_syst = rest
            elif k.startswith("param") and "syst" in k:
                cnt = int(rest.split()[0])
                for _ in range(cnt):
                    sac.params.append(entry(lines[i]))
                    i += 1
            elif k.startswith("pr") and "cision" in k:
                sac.precision = _num(rest)
            elif k.startswith("min_f"):
                # "Min_f():" -> key 'min_f()'
                sac.min_f = _num(rest.split()[0])
            elif k.startswith("nombre_de_variables"):
                nvar = int(rest.split()[0])
                sac._nvar_declared = nvar
            elif k.startswith("int") and "partir" in k:
                sac.integrate_from = int(rest.split()[0])
            elif k.startswith("post"):
                sac.post_from = int(rest.split()[0])
            elif k.startswith("valeurs_initiales"):
                cnt = getattr(sac, "_nvar_declared", None)
                if cnt is None:
                    raise ValueError("Valeurs_initiales before Nombre_de_variables")
                for _ in range(cnt):
                    sac.init.append(entry(lines[i]))
                    i += 1
            elif k == "x0":
                sac.x0 = _num(rest)
            elif k == "xf":
                sac.xf = _num(rest)
            elif k == "hout":
                sac.hout = _num(rest)
            elif k == "h0":
                sac.h0 = _num(rest)
            elif k == "tol":
                sac.tol = _num(rest)
            elif k.startswith("variables_observ"):
                sac._nobs = int(rest.split()[0])
            elif k.startswith("liste_de_leurs"):
                sac.observed = [int(v) for v in rest.split()]
            elif k.startswith("contraintes"):
                sac.constraints = rest
            elif k.startswith("var_indep"):
                sac.indep_name = rest
            else:
                sac.extra.append(line)
        nobs = getattr(sac, "_nobs", None)
        if nobs is not None and len(sac.observed) != nobs:
            sac.observed = sac.observed[:nobs]
        for attr in ("_nvar_declared", "_nobs"):
            if hasattr(sac, attr):
                delattr(sac, attr)
        return sac

    # ------------------------------------------------------------------ write
    def to_text(self, precise: bool = False) -> str:
        """Text of the file. precise=True writes values with 15 digits (.sao)."""
        vfmt = "{:.15e}" if precise else "{:.4e}"

        def e2(x):  # C "%.2e"
            return "{:.2e}".format(x)

        def eline(e: Entry) -> str:
            return "{}\t{}\t{}\t{:.1e}\t{:.1e}".format(
                pad_name(e.name), vfmt.format(e.value), e.flag, e.vmin, e.vmax)

        out = [f"Nom_syst:\t{self.nom_syst}",
               f"paramètres_du_système:\t{self.np}"]
        out += [eline(e) for e in self.params]
        out += [f"Précision:\t{e2(self.precision)}",
                f"Min_f():\t{e2(self.min_f)}",
                f"Nombre_de_variables:\t{self.nvar}",
                f"intégrer_à_partir_de:\t{self.integrate_from}",
                f"post_à_partir_de:\t{self.post_from}",
                "Valeurs_initiales:"]
        out += [eline(e) for e in self.init]
        out += [f"x0:\t\t{e2(self.x0)}",
                f"xf:\t\t{e2(self.xf)}",
                f"hout:\t\t{e2(self.hout)}",
                f"h0:\t\t{e2(self.h0)}",
                f"tol:\t\t{e2(self.tol)}",
                f"variables_observées:\t{len(self.observed)}",
                "liste_de_leurs_numéros:" + "".join(f"{v:3d}" for v in self.observed),
                f"Contraintes:\t{self.constraints}",
                f"Var_indep:\t{self.indep_name}"]
        out += self.extra
        return self.newline.join(out) + self.newline

    def write(self, path: str, precise: bool = False) -> None:
        text = self.to_text(precise)
        with open(path, "wb") as f:
            f.write(text.encode(self.encoding, errors="replace"))

    # ------------------------------------------------------------- adjustables
    def adjustable_entries(self):
        """List of (kind, index, Entry) for adjustable params and initial values."""
        out = [("p", i, e) for i, e in enumerate(self.params) if e.adjustable]
        out += [("c", i, e) for i, e in enumerate(self.init) if e.adjustable]
        return out
