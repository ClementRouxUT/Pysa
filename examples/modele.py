"""Model file "modèle.cpp" translated to Python (pysa).

    2 SO2  <=>  (SO2)2                      kd1, kd-1
    (SO2)2 + 13  <=>  14 + SO2              k1, k-1
    (SO2)2 + 13  -->  15                    k2

Variables (ca[k] / y[k]):  0 SO2, 1 (SO2)2, 2 "13", 3 "14", 4 "15"
Parameters p[0..4]:        kd1, kd-1, k1, k-1, k2

Flags (switches), as in the original file:
  flag[0] ON : all parameters made positive before the calculation
  flag[1] ON : no numerical integration
  flag[2] ON : noise added to variables 1, 2 and 3
"""
from pysa.model import *  # noqa: F401,F403  (exp, log, sqrt, fabs, pow, ...)

NOM_SYST = "exemple1"
AUTEUR = "DL"
N_DIFF = 5          # number of differential equations
FIRST_VAR = 0       # number of the first integrated variable

FLAG_TEXT = {
    0: "ON : paramètres tous positifs",
    1: "ON : pas d'intégration numérique",
    2: "ON : bruitage des absorbances (variables 1,2 et3)",
}


def eqdiff(x, y, p):
    r0 = p[0] * y[0] * y[0]        # 2 SO2 --> (SO2)2
    r1 = p[1] * y[1]               # (SO2)2 --> 2 SO2
    r2 = p[2] * y[2] * y[1]        # (SO2)2 + 13 --> 14 + SO2
    r3 = p[3] * y[3] * y[0]        # 14 + SO2 --> (SO2)2 + 13
    r4 = p[4] * y[1] * y[2]        # (SO2)2 + 13 --> 15
    return [
        -2 * r0 + 2 * r1,               # SO2
        r0 - r1 - r2 + r3 - r4,         # (SO2)2
        -r2 + r3 - r4,                  # 13
        r2 - r3,                        # 14
        r4,                             # 15
    ]


def jacobian(x, y, p):
    """Optional analytical Jacobian d(dy_i)/d(y_j): speeds up the stiff solver."""
    J = [[0.0] * 5 for _ in range(5)]
    # partial derivatives of the rates
    dr0 = [2 * p[0] * y[0], 0, 0, 0, 0]
    dr1 = [0, p[1], 0, 0, 0]
    dr2 = [0, p[2] * y[2], p[2] * y[1], 0, 0]
    dr3 = [p[3] * y[3], 0, 0, p[3] * y[0], 0]
    dr4 = [0, p[4] * y[2], p[4] * y[1], 0, 0]
    for j in range(5):
        J[0][j] = -2 * dr0[j] + 2 * dr1[j]
        J[1][j] = dr0[j] - dr1[j] - dr2[j] + dr3[j] - dr4[j]
        J[2][j] = -dr2[j] + dr3[j] - dr4[j]
        J[3][j] = dr2[j] - dr3[j]
        J[4][j] = dr4[j]
    return J


def fappel(s):
    # flag[0]: all parameters positive before any calculation
    if s.flag[0]:
        s.p[:] = fabs(s.p)

    # numerical integration (srkvi) unless flag[1] is ON
    if not s.flag[1]:
        s.integrate()

    # optional noise on variables 1, 2 and 3 (flag[2]).
    # The C++ file uses p[11] as amplitude, but the command file has only
    # 5 parameters: p[11] does not exist.  s.par(11, default) returns
    # p[11] if it exists, otherwise the default amplitude below.
    if s.flag[2]:
        d = s.par(11, 1e-3)
        s.bruit(1, d)
        s.bruit(2, d)
        s.bruit(3, d)
