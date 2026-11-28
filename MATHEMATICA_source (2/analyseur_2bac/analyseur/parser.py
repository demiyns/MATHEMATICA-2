"""Lecture sécurisée des expressions saisies par l'élève (syntaxe française tolérée)."""
from __future__ import annotations
import re
import sympy as sp
from sympy.parsing.sympy_parser import (parse_expr, standard_transformations,
                                        implicit_multiplication_application, convert_xor)

x = sp.Symbol("x", real=True)
y = sp.Symbol("y", real=True)


class MathInputError(Exception):
    """Erreur de saisie ou expression non prise en charge (message en français)."""


FUNCS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "cot": sp.cot,
    "exp": sp.exp, "ln": sp.log, "log": sp.log,          # log est lu comme ln
    "sqrt": sp.sqrt, "racine": sp.sqrt, "abs": sp.Abs,
    "arctan": sp.atan, "atan": sp.atan, "arcsin": sp.asin, "asin": sp.asin,
    "arccos": sp.acos, "acos": sp.acos,
    "sh": sp.sinh, "ch": sp.cosh, "th": sp.tanh, "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
}
LOCALS = dict(FUNCS, x=x, pi=sp.pi, e=sp.E)
ALLOWED = (sp.Add, sp.Mul, sp.Pow, sp.Abs, sp.sin, sp.cos, sp.tan, sp.cot, sp.exp, sp.log,
           sp.asin, sp.acos, sp.atan, sp.sinh, sp.cosh, sp.tanh)
TRANSF = standard_transformations + (implicit_multiplication_application, convert_xor)


def _abs_bars(s: str) -> str:
    """Transforme |u| en Abs(u) (barres imbriquées acceptées)."""
    out, stack = [], 0
    prev = ""
    for ch in s:
        if ch == "|":
            is_open = prev == "" or prev in "(+-*/^,[=<>" or prev == "\x00"
            if is_open:
                out.append("Abs("); stack += 1; prev = "\x00"
            else:
                out.append(")"); stack -= 1; prev = ")"
            continue
        out.append(ch)
        if not ch.isspace():
            prev = ch
    if stack != 0:
        raise MathInputError("Barres de valeur absolue mal appariées.")
    return "".join(out)


def _normalize(s: str) -> str:
    s = s.strip()
    if not s:
        raise MathInputError("Expression vide.")
    for a, b in (("²", "**2"), ("³", "**3"), ("×", "*"), ("÷", "/"), ("−", "-"), ("–", "-"),
                 ("π", "pi"), ("≤", "<="), ("≥", ">="), ("≠", "!="), ("^", "**")):
        s = s.replace(a, b)
    s = re.sub(r"√\s*\(", "sqrt(", s)
    s = re.sub(r"√\s*([A-Za-z0-9.]+)", r"sqrt(\1)", s)
    s = re.sub(r"^\s*f\(x\)\s*=", "", s)
    names = "|".join(sorted(FUNCS, key=len, reverse=True))
    s = re.sub(rf"(?<=[x\)\d])(?=(?:{names})\s*\()", "*", s)       # xsin(x) -> x*sin(x)
    s = re.sub(r"(?<=x)(?=e(?![A-Za-z]))", "*", s)                  # xe^x -> x*e^x
    s = _abs_bars(s)
    return s


def _check(expr):
    if not isinstance(expr, sp.Expr):
        raise MathInputError("L'expression n'est pas une fonction numérique de x.")
    if expr.free_symbols - {x}:
        raise MathInputError("Seule la variable x est autorisée.")
    for n in sp.preorder_traversal(expr):
        if n.is_Atom or isinstance(n, ALLOWED):
            continue
        raise MathInputError(f"Expression non prise en charge : {sp.sstr(n)}")
    if expr.has(sp.zoo, sp.nan):
        raise MathInputError("L'expression contient une valeur indéfinie.")
    return expr


def parse_function(s: str) -> sp.Expr:
    """'x^2-3x+1', '|x-1|/x', 'e^x/(x-1)', 'ln(x)/sqrt(x)'... -> expression SymPy."""
    try:
        expr = parse_expr(_normalize(s), local_dict=dict(LOCALS), transformations=TRANSF, evaluate=True)
    except MathInputError:
        raise
    except Exception as ex:
        raise MathInputError(f"Impossible de lire l'expression « {s} » ({type(ex).__name__}).")
    return _check(sp.sympify(expr))


def parse_number(s: str) -> sp.Expr:
    """Nombre exact : '2', '-1/2', 'sqrt(2)', 'pi/2', 'oo', '+oo', '-oo'."""
    t = s.strip().replace("∞", "oo").replace("+oo", "oo")
    if t in ("oo", "inf", "+inf"):
        return sp.oo
    if t in ("-oo", "-inf"):
        return -sp.oo
    e = parse_function(t)
    if e.free_symbols:
        raise MathInputError(f"« {s} » doit être un nombre.")
    return e


def parse_condition(s: str):
    """'x<1', '1<=x<3', 'x>=2', 'x!=0', 'x<0 ou x>2', 'sinon' -> relation SymPy (ou True)."""
    t = s.strip()
    if t == "" or t.lower() in ("sinon", "autre", "true", "reste"):
        return sp.true
    t = _normalize(t)
    if re.search(r"\bou\b", t):
        return sp.Or(*[parse_condition(p) for p in re.split(r"\bou\b", t)])
    if re.search(r"\bet\b", t):
        return sp.And(*[parse_condition(p) for p in re.split(r"\bet\b", t)])
    parts = re.split(r"(<=|>=|!=|==|<|>)", t)
    if len(parts) < 3:
        raise MathInputError(f"Condition non reconnue : « {s} ».")
    ops = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge, "!=": sp.Ne, "==": sp.Eq}
    operands = [_check(sp.sympify(parse_expr(p, local_dict=dict(LOCALS), transformations=TRANSF)))
                for p in parts[0::2]]
    rels = [ops[o](operands[i], operands[i + 1]) for i, o in enumerate(parts[1::2])]
    return sp.And(*rels) if len(rels) > 1 else rels[0]


def parse_interval(s: str):
    """'[0 ; pi]', ']1 ; +oo[', '[-1;1[' -> Interval SymPy."""
    t = s.strip().replace("∞", "oo").replace("−", "-")
    if len(t) < 5 or t[0] not in "[]" or t[-1] not in "[]":
        raise MathInputError("Intervalle attendu sous la forme [a ; b], ]a ; b[, [a ; +oo[ ...")
    body = t[1:-1]
    sep = ";" if ";" in body else ","
    parts = body.split(sep)
    if len(parts) != 2:
        raise MathInputError("Un intervalle contient exactement deux bornes séparées par « ; ».")
    a, b = parse_number(parts[0]), parse_number(parts[1])
    if a == b or (a != -sp.oo and b != sp.oo and bool(a > b)):
        raise MathInputError("Les bornes de l'intervalle sont dans le mauvais ordre.")
    lo = t[0] == "]" or a == -sp.oo
    ro = t[-1] == "[" or b == sp.oo
    return sp.Interval(a, b, lo, ro)
