"""Best-effort converter of an Sa C++ model file (.cpp) into a pysa model (.py).

It translates:
  * Identification(): nom_syst, n_diff, first_var, Auteur, flag_text[i]
  * eqdiff(): local declarations, assignments, dy[i] = ..., if/else blocks,
    C math functions (pow, exp, log, fabs, sqrt ...)
  * fappel(): the usual patterns (flag[0] -> fabs of the parameters,
    srkvi call, bruit(k, d) calls inside if (flag[i]) blocks).
    Anything else in fappel() is copied as comments, to be ported by hand.

Always read the generated file before using it.
"""
from __future__ import annotations

import re
import sys
from typing import List, Optional, Tuple


def _read(path: str) -> str:
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def _strip_comments(code: str) -> str:
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    return code


def _function_body(code: str, name: str) -> Optional[str]:
    m = re.search(r"\b(?:void|double|int)\s+" + name + r"\s*\([^)]*\)\s*\{", code)
    if not m:
        return None
    i = m.end()
    depth = 1
    j = i
    while j < len(code) and depth:
        if code[j] == "{":
            depth += 1
        elif code[j] == "}":
            depth -= 1
        j += 1
    return code[i:j - 1]


_FUNCS = {"fabs": "abs", "pow": "pow", "exp": "exp", "log": "log", "log10": "log10",
          "sqrt": "sqrt", "sin": "sin", "cos": "cos", "tan": "tan"}


def _expr(e: str) -> str:
    e = e.strip()
    e = re.sub(r"\(\s*double\s*\)", "", e)          # casts
    e = re.sub(r"\(\s*int\s*\)", "int", e)
    e = e.replace("&&", " and ").replace("||", " or ")
    e = re.sub(r"!(?!=)", " not ", e)
    e = re.sub(r"\btrue\b", "True", e)
    e = re.sub(r"\bfalse\b", "False", e)
    e = re.sub(r"\bM_PI\b", "M_PI", e)
    e = re.sub(r"(\d+\.?\d*)[fF]\b", r"\1", e)
    # ternary a ? b : c  (simple, non nested)
    m = re.match(r"^(.*?)\?(.*?):(.*)$", e)
    if m:
        e = f"({_expr(m.group(2))} if {_expr(m.group(1))} else {_expr(m.group(3))})"
    return re.sub(r"\s+", " ", e).strip()


def _tokenize_statements(body: str) -> List[str]:
    """Split C code into statements and braces."""
    out, cur, depth = [], "", 0
    i = 0
    while i < len(body):
        c = body[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        if depth == 0 and c in ";{}":
            if cur.strip():
                out.append(cur.strip())
            if c in "{}":
                out.append(c)
            cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def _translate_block(stmts: List[str], indent: int, warnings: List[str],
                     special=None) -> List[str]:
    lines: List[str] = []
    pad = "    " * indent
    i = 0
    pending_block = False
    while i < len(stmts):
        s = stmts[i]
        i += 1
        if s == "{":
            indent += 1
            pad = "    " * indent
            pending_block = False
            continue
        if s == "}":
            if lines and lines[-1].rstrip().endswith(":"):
                lines.append(pad + "pass")
            indent -= 1
            pad = "    " * indent
            continue
        # if / else if / else
        m = _match_if(s)
        if m or re.match(r"^else\b", s):
            if m:
                kw, cond, rest = m
                head = f"{kw} {_expr(cond)}:"
                rest = rest.strip()
            else:
                head = "else:"
                rest = s[4:].strip()
            lines.append(pad + head)
            if rest:   # single statement on the same line
                lines += _translate_block([rest], indent + 1, warnings, special)
            elif i < len(stmts) and stmts[i] != "{":
                lines += _translate_block([stmts[i]], indent + 1, warnings, special)
                i += 1
            continue
        if re.match(r"^(for|while|do|switch)\b", s):
            warnings.append(f"loop/switch not translated: {s}")
            lines.append(pad + f"# TODO translate by hand: {s}")
            continue
        # declarations: double a, b = 1, c;
        m = re.match(r"^(?:const\s+)?(?:double|float|int|long double|bool)\s+(.*)$", s, re.S)
        if m:
            for part in _split_commas(m.group(1)):
                if "=" in part:
                    name, val = part.split("=", 1)
                    lines.append(pad + f"{name.strip()} = {_expr(val)}")
            continue
        if special:
            t = special(s, pad)
            if t is not None:
                lines += t
                continue
        # compound assignment / plain assignment / expression
        m = re.match(r"^([\w\[\]\s\.]+?)\s*([+\-*/]?=)\s*(.*)$", s, re.S)
        if m and m.group(2) in ("=", "+=", "-=", "*=", "/="):
            lines.append(pad + f"{m.group(1).strip()} {m.group(2)} {_expr(m.group(3))}")
            continue
        m = re.match(r"^(\w+)\s*(\+\+|--)$", s) or re.match(r"^(\+\+|--)\s*(\w+)$", s)
        if m:
            var = m.group(1) if m.group(1) not in ("++", "--") else m.group(2)
            op = "+=" if "++" in s else "-="
            lines.append(pad + f"{var} {op} 1")
            continue
        if s.startswith("return"):
            continue
        warnings.append(f"statement not translated: {s}")
        lines.append(pad + f"# TODO translate by hand: {s}")
    return lines


def _match_if(s: str):
    """'if (cond) rest' / 'else if (cond) rest' with balanced parentheses."""
    m = re.match(r"^(else\s+if|if)\s*\(", s)
    if not m:
        return None
    depth, j = 1, m.end()
    while j < len(s) and depth:
        if s[j] == "(":
            depth += 1
        elif s[j] == ")":
            depth -= 1
        j += 1
    kw = "elif" if m.group(1).startswith("else") else "if"
    return kw, s[m.end():j - 1], s[j:]


def _split_commas(s: str) -> List[str]:
    out, cur, depth = [], "", 0
    for c in s:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return [p.strip() for p in out if p.strip()]


def convert(cpp_text: str) -> Tuple[str, List[str]]:
    warnings: List[str] = []
    code = _strip_comments(cpp_text)

    ident = _function_body(code, "Identification") or ""

    def grab(pattern, default=None):
        m = re.search(pattern, ident)
        return m.group(1) if m else default

    nom = grab(r'nom_syst\s*=\s*"([^"]*)"', "modele")
    n_diff = grab(r"n_diff\s*=\s*(\d+)")
    first_var = grab(r"first_var\s*=\s*(\d+)", "0")
    auteur = grab(r'Auteur\s*=\s*"([^"]*)"', "")
    flags = dict((int(k), v) for k, v in re.findall(r'flag_text\[(\d+)\]\s*=\s*"([^"]*)"', ident))
    if n_diff is None:
        warnings.append("n_diff not found in Identification(): set N_DIFF by hand")
        n_diff = "0"

    # ---------------------------------------------------------------- eqdiff
    eq_body = _function_body(code, "eqdiff")
    if eq_body is None:
        raise ValueError("eqdiff() not found in the C++ file")
    eq_lines = _translate_block(_tokenize_statements(eq_body), 1, warnings)
    # dy[i] = ... assignments -> keep, return dy
    eq_py = ["def eqdiff(x, y, p):",
             f"    dy = [0.0] * {n_diff}"] + eq_lines + ["    return dy"]

    # ---------------------------------------------------------------- fappel
    fa_body = _function_body(code, "fappel") or ""
    fa_raw = _function_body(_strip_comments(cpp_text), "fappel") or ""

    def special(s, pad):
        if re.match(r"^srkvi\s*\(", s):
            return [pad + "s.integrate()"]
        m = re.match(r"^bruit\s*\(\s*(.+?)\s*,\s*(.+)\)$", s, re.S)
        if m:
            amp = _expr(m.group(2))
            amp = re.sub(r"\bp\[(\d+)\]", r"s.par(\1)", amp)
            return [pad + f"s.bruit({_expr(m.group(1))}, {amp})"]
        return None

    stmts = _tokenize_statements(fa_body)
    # standard loop "for (i = 0; i < np; i++) p[i] = fabs(p[i]);"
    fa_text = re.sub(r"for\s*\(\s*(?:int\s+)?i\s*=\s*0\s*;\s*i\s*<\s*np\s*;\s*i\+\+\s*\)\s*"
                     r"(?:\{\s*p\[i\]\s*=\s*fabs\s*\(\s*p\[i\]\s*\)\s*;\s*\}"
                     r"|p\[i\]\s*=\s*fabs\s*\(\s*p\[i\]\s*\)\s*;)",
                     "__ABS_ALL__;", fa_body)
    stmts = _tokenize_statements(fa_text)

    def special2(s, pad):
        if s == "__ABS_ALL__":
            return [pad + "s.p[:] = abs(s.p)"]
        return special(s, pad)

    fa_lines = _translate_block(stmts, 1, warnings, special2)
    fa_lines = [re.sub(r"\bflag\[", "s.flag[", l) for l in fa_lines]
    fa_lines = [re.sub(r"(?<![\w.])p\[", "s.p[", l) for l in fa_lines]
    fa_lines = [re.sub(r"(?<![\w.])ca\[", "s.ca[", l) for l in fa_lines]
    fa_lines = [re.sub(r"(?<![\w.])ind\[", "s.ind[", l) for l in fa_lines]
    fa_lines = [re.sub(r"\bs\.flag\[(\d+)\] == False", r"not s.flag[\1]", l) for l in fa_lines]
    fa_lines = [re.sub(r"\bs\.flag\[(\d+)\] == True", r"s.flag[\1]", l) for l in fa_lines]
    if not any(l.strip() and not l.strip().startswith("#") for l in fa_lines):
        fa_lines = ["    s.integrate()"]

    out = ['"""Model converted automatically from C++ by pysa.cpp2py.',
           "",
           "Check every line before use (search for TODO).",
           '"""',
           "from pysa.model import *  # noqa: F401,F403",
           "",
           f'NOM_SYST = "{nom}"',
           f'AUTEUR = "{auteur}"',
           f"N_DIFF = {n_diff}",
           f"FIRST_VAR = {first_var}",
           "",
           "FLAG_TEXT = {"]
    out += [f"    {k}: {v!r}," for k, v in sorted(flags.items())]
    out += ["}", "", ""]
    out += eq_py
    out += ["", "", "def fappel(s):"]
    out += fa_lines
    out += ["", "", "# Original C++ fappel(), for reference:"]
    out += ["# " + l for l in fa_raw.strip().splitlines()]
    if warnings:
        out += ["", "# Conversion warnings:"] + ["#   " + w for w in warnings]
    # integer division warning
    if re.search(r"(?<![\w.])\d+\s*/\s*\d+(?![\w.])", eq_body):
        warnings.append("integer division (e.g. 1/2) found in eqdiff: in C it is "
                        "an integer division, in Python a real one - check it")
    return "\n".join(out) + "\n", warnings


def convert_file(cpp_path: str, py_path: str) -> List[str]:
    text, warnings = convert(_read(cpp_path))
    with open(py_path, "w", encoding="utf-8") as f:
        f.write(text)
    return warnings


if __name__ == "__main__":
    w = convert_file(sys.argv[1], sys.argv[2])
    for x in w:
        print("warning:", x)
