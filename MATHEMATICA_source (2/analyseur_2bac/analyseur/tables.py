"""Tableaux de signes / variations / concavité (style manuel marocain) : HTML, grille texte, PDF."""
from __future__ import annotations
from dataclasses import dataclass, field

CSS = """
<style>
table.tm{border-collapse:collapse;margin:10px 0;font-family:'Times New Roman',serif;font-size:17px}
table.tm td,table.tm th{border:1.5px solid #222;padding:4px 10px;text-align:center;min-width:46px}
table.tm th{background:#eef3fb;font-style:italic;white-space:nowrap}
table.tm td.pt{font-weight:bold}
table.tm td.hach{background:repeating-linear-gradient(45deg,#fff,#fff 4px,#999 4px,#999 5px)}
table.tm td.var{height:96px;padding:0 6px}
table.tm td.arrow{font-size:30px;color:#b00020}
table.tm div.fl{display:flex;height:100%;align-items:stretch;justify-content:center;gap:6px}
table.tm div.fl span{align-self:center}
table.tm .tp{align-self:flex-start!important}table.tm .bt{align-self:flex-end!important}
</style>
"""


@dataclass
class TableData:
    kind: str                 # 'signes' | 'variations' | 'concavite'
    title: str
    points: list              # étiquettes des valeurs de x (y compris -∞ et +∞)
    row_label: str            # ex. "f'(x)"
    marks: list               # par point : '0', '‖' ou ''
    signs: list               # par intervalle : '+', '-', '0' ou '' (hors domaine : hachuré)
    fn_label: str = ""        # ex. "f" (ligne des variations / de la concavité)
    arrows: list = None       # par intervalle : '↗','↘','→','∪','∩' ou ''
    values: list = None       # par point : (gauche, droite|None)
    notes: list = field(default_factory=list)
    var_label: str = "x"


def _valign(t, i, side):
    """Position verticale d'une valeur selon les flèches voisines."""
    ar = t.arrows
    if side == "L" and i > 0:
        a = ar[i - 1]
        return "tp" if a == "↗" else "bt" if a == "↘" else ""
    if side == "R" and i < len(t.points) - 1:
        a = ar[i]
        return "bt" if a == "↗" else "tp" if a == "↘" else ""
    return ""


def to_html(t: TableData) -> str:
    n = len(t.points)
    h = [CSS, '<table class="tm">']
    h.append(f'<tr><th>{t.var_label}</th>' + "".join(
        f'<td class="pt">{t.points[i]}</td>' + ('<td></td>' if i < n - 1 else "") for i in range(n)) + "</tr>")
    cells = []
    for i in range(n):
        cells.append(f'<td>{t.marks[i]}</td>')
        if i < n - 1:
            s = t.signs[i]
            cells.append(f'<td class="hach"></td>' if s == "" else f"<td>{s if s != '0' else '0'}</td>")
    h.append(f'<tr><th>{t.row_label}</th>' + "".join(cells) + "</tr>")
    if t.arrows is not None:
        cells = []
        for i in range(n):
            L, R = t.values[i]
            if R is None:
                pos = _valign(t, i, "L") or _valign(t, i, "R")
                cells.append(f'<td class="var"><div class="fl"><span class="{pos}">{L}</span></div></td>')
            else:
                cells.append(f'<td class="var"><div class="fl"><span class="{_valign(t, i, "L")}">{L}</span>'
                             f'<span>‖</span><span class="{_valign(t, i, "R")}">{R}</span></div></td>')
            if i < n - 1:
                a = t.arrows[i]
                cells.append('<td class="hach"></td>' if a == "" else f'<td class="arrow">{a}</td>')
        h.append(f'<tr><th>{t.fn_label}</th>' + "".join(cells) + "</tr>")
    h.append("</table>")
    return "".join(h)


def to_grid(t: TableData) -> list:
    """Grille de chaînes (pour le PDF et les tests) : une liste de lignes."""
    n = len(t.points)
    r1, r2, r3 = [t.var_label], [t.row_label], [t.fn_label]
    for i in range(n):
        r1 += [t.points[i]] + ([""] if i < n - 1 else [])
        r2 += [t.marks[i]] + ([t.signs[i] if t.signs[i] else "////"] if i < n - 1 else [])
        if t.arrows is not None:
            L, R = t.values[i]
            r3 += [L if R is None else f"{L} ‖ {R}"] + ([t.arrows[i] if t.arrows[i] else "////"] if i < n - 1 else [])
    return [r1, r2] + ([r3] if t.arrows is not None else [])


def to_text(t: TableData) -> str:
    g = to_grid(t)
    w = [max(len(str(r[j])) for r in g) for j in range(len(g[0]))]
    return "\n".join(" | ".join(str(c).center(w[j]) for j, c in enumerate(r)) for r in g)
