"""Utilisation en ligne de commande : python -m analyseur.cli "x^2-3x+1" [--restrict "[0 ; pi]"]"""
import argparse
from .analyzer import Params, analyze
from .tables import to_text


def main(argv=None):
    ap = argparse.ArgumentParser(description="Analyse complète d'une fonction (2BAC)")
    ap.add_argument("expr"); ap.add_argument("--restrict", default=""); ap.add_argument("--tangent", default="")
    ap.add_argument("--points", default=""); ap.add_argument("--g", default="x"); ap.add_argument("--k", default="")
    a = ap.parse_args(argv)
    res = analyze(Params(expr=a.expr, restrict=a.restrict, tangent_a=a.tangent, points=a.points, g_expr=a.g, ks=a.k))
    for s in res.sections:
        print("\n" + "=" * 70 + "\n" + s.title + "\n" + "=" * 70)
        for st in s.steps:
            print(f"\n* {st.title}  [{st.status}]")
            if st.rule: print("  Règle   :", st.rule)
            for c in st.calc: print("    ", c)
            if st.result: print("  Résultat:", st.result)
            if st.explain: print("  Explic. :", st.explain)
        for t in s.tables:
            print("\n" + t.title + "\n" + to_text(t))


if __name__ == "__main__":
    main()
