"""Experimental data (.exp) and weight (.saw) files.

.exp : purely numeric text file. Column 1 = independent variable (time),
       columns 2.. = observed variables, in the order given by
       'liste_de_leurs_numéros' in the .sac file.  A missing value is written
       ABSENT.  Separators: blanks, tabs, ';' or ','  (a decimal comma is
       accepted when the separator is not a comma).
.saw : weights, same layout as the observed columns of the .exp file
       (one column per observed variable, one line per experimental point),
       optionally preceded by the X column (detected automatically).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

import numpy as np

ABSENT = "ABSENT"


def _parse_token(tok: str) -> float:
    t = tok.strip()
    if not t:
        return np.nan
    if t.upper().startswith("ABS") or t.upper() in ("NAN", "NA", "-"):
        return np.nan
    return float(t.replace(",", ".").replace("D", "e").replace("d", "e"))


def read_table(path: str) -> np.ndarray:
    rows = []
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith(("#", "//", ";")):
            continue
        if ";" in s:
            toks = [t for t in s.split(";")]
        elif "\t" in s or " " in s:
            toks = s.split()
        elif s.count(",") >= 1 and not re.match(r"^-?\d+,\d+$", s):
            toks = s.split(",")
        else:
            toks = [s]
        try:
            rows.append([_parse_token(t) for t in toks])
        except ValueError:
            raise ValueError(
                f"{path}, line {lineno}: the file must not contain text "
                f"(except ABSENT): {line!r}")
    if not rows:
        raise ValueError(f"{path}: no data")
    ncol = max(len(r) for r in rows)
    arr = np.full((len(rows), ncol), np.nan)
    for i, r in enumerate(rows):
        arr[i, :len(r)] = r
    return arr


@dataclass
class ExpData:
    x: np.ndarray                    # (npt,)
    y: np.ndarray                    # (npt, nobs)  NaN = ABSENT
    observed: List[int]              # model variable numbers of the columns
    weights: Optional[np.ndarray] = None   # (npt, nobs)
    path: Optional[str] = None
    weights_path: Optional[str] = None

    @property
    def npt(self) -> int:
        return len(self.x)

    @property
    def nobs(self) -> int:
        return self.y.shape[1]

    @property
    def n_valid(self) -> int:
        return int(np.isfinite(self.y).sum())

    @classmethod
    def read(cls, path: str, observed: List[int]) -> "ExpData":
        arr = read_table(path)
        if arr.shape[1] < 2:
            raise ValueError(f"{path}: at least 2 columns are needed (X and Y)")
        nobs = arr.shape[1] - 1
        if observed and nobs != len(observed):
            if nobs > len(observed):
                arr = arr[:, :len(observed) + 1]
                nobs = len(observed)
            else:
                raise ValueError(
                    f"{path}: {nobs} observed columns but {len(observed)} "
                    f"observed variables declared in the command file")
        if not observed:
            observed = list(range(nobs))
        x = arr[:, 0]
        if np.any(~np.isfinite(x)):
            raise ValueError(f"{path}: the independent variable cannot be ABSENT")
        order = np.argsort(x, kind="stable")
        if np.any(order != np.arange(len(x))):
            arr = arr[order]
            x = arr[:, 0]
        return cls(x=x.copy(), y=arr[:, 1:].copy(), observed=list(observed),
                   path=path)

    def load_weights(self, path: str) -> None:
        arr = read_table(path)
        if arr.shape[0] != self.npt:
            raise ValueError(f"{path}: {arr.shape[0]} lines, {self.npt} expected")
        if arr.shape[1] == self.nobs + 1:
            arr = arr[:, 1:]
        if arr.shape[1] != self.nobs:
            raise ValueError(f"{path}: {arr.shape[1]} columns, {self.nobs} expected")
        self.weights = np.nan_to_num(arr, nan=0.0)
        self.weights_path = path

    def set_sigma(self, sigmas) -> None:
        """Weights from a standard deviation per observed variable: w = 1/sigma^2."""
        s = np.asarray(sigmas, float)
        w = 1.0 / s ** 2
        self.weights = np.tile(w, (self.npt, 1))

    def write(self, path: str, fmt: str = "%.6e") -> None:
        write_exp(path, self.x, self.y, fmt)

    def write_weights(self, path: str, fmt: str = "%.6e") -> None:
        if self.weights is None:
            raise ValueError("no weights")
        with open(path, "w", newline="") as f:
            for row in self.weights:
                f.write("\t".join(fmt % v for v in row) + "\r\n")


def write_exp(path: str, x, y, fmt: str = "%.6e") -> None:
    y = np.atleast_2d(np.asarray(y, float))
    if y.shape[0] != len(x):
        y = y.T
    with open(path, "w", newline="") as f:
        for xi, row in zip(x, y):
            vals = [fmt % xi] + [ABSENT if not np.isfinite(v) else fmt % v for v in row]
            f.write("\t".join(vals) + "\r\n")
