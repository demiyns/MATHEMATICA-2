"""Bibliothèque d'exemples (catégorie -> liste de (titre, Params-dict))."""
EXAMPLES = {
    "Polynômes": [("x³ − 3x + 1", dict(expr="x^3-3x+1")), ("x⁴ − 2x²", dict(expr="x^4-2x^2")), ("x² − 2x", dict(expr="x^2-2x", inv_interval="]-oo ; 1]"))],
    "Fonctions rationnelles": [("(x² + 1)/(x − 2)", dict(expr="(x^2+1)/(x-2)")), ("(2x + 1)/(x − 1)", dict(expr="(2x+1)/(x-1)")), ("(x² − 1)/(x − 1)", dict(expr="(x^2-1)/(x-1)"))],
    "Fonctions radicales": [("√(x² − 1)", dict(expr="sqrt(x^2-1)")), ("√(x + 1) − √x", dict(expr="sqrt(x+1)-sqrt(x)")), ("x + √x", dict(expr="x+sqrt(x)"))],
    "Logarithmes": [("ln(x)/x", dict(expr="ln(x)/x")), ("ln(x² − 1)", dict(expr="ln(x^2-1)")), ("x ln(x)", dict(expr="x*ln(x)"))],
    "Exponentielles": [("x e^(−x)", dict(expr="x*e^(-x)")), ("e^x/(x − 1)", dict(expr="e^x/(x-1)")), ("e^x − x − 2", dict(expr="e^x-x-2"))],
    "Valeur absolue": [("|x² − 1|", dict(expr="|x^2-1|")), ("|x − 1| + |x + 1|", dict(expr="|x-1|+|x+1|"))],
    "Trigonométriques": [("sin x + cos x sur [0 ; 2π]", dict(expr="sin(x)+cos(x)", restrict="[0 ; 2*pi]")), ("tan x sur [0 ; π]", dict(expr="tan(x)", restrict="[0 ; pi]"))],
    "Par morceaux": [("x² si x < 1 ; 2x − 1 si x ≥ 1", dict(pieces=[("x^2", "x<1"), ("2x-1", "x>=1")])),
                     ("x² − 1 si x < 0 ; √x si x ≥ 0", dict(pieces=[("x^2-1", "x<0"), ("sqrt(x)", "x>=0")]))],
}
