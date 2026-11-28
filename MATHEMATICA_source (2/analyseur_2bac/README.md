# 📐 Analyseur de fonctions — 2BAC (Maroc)

Application Streamlit qui réalise l'étude complète d'une fonction f(x) « comme en examen » :
domaine, parité, limites, continuité, dérivabilité, dérivées, asymptotes, position relative, tableau de variations,
tangente, concavité, inflexions, équations, fonction réciproque, courbe interactive, export PDF.
Chaque résultat est présenté : **règle → calcul → résultat → explication en français simple**, avec un **statut**
(prouvé / vérifié numériquement / approché / non déterminé).

## Installation
```bash
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```
## Exécution
```bash
streamlit run app.py                                   # interface graphique
python -m analyseur.cli "(x^2+1)/(x-1)"                # même analyse en texte, dans le terminal
python -m analyseur.cli "tan(x)" --restrict "[0 ; pi]"
python -m unittest discover -s tests -v                # tests mathématiques (ou : pytest)
```
## Architecture
```
app.py                  interface Streamlit (français) : saisie, sections dépliables, graphique, PDF
analyseur/
  parser.py             lecture sécurisée de la saisie (|x|, ^, e^x, ln, sqrt, intervalles, conditions)
  core.py               Func (fonction par morceaux), limites + contrôle numérique, racines, analyse de signe
  domain.py parity.py limits.py continuity.py (continuité + dérivabilité) derivatives.py
  asymptotes.py variations.py (variations, concavité, inflexions) tangent.py
  equations.py (résolution + position relative) inverse.py
  tables.py             tableaux de signes / variations / concavité (HTML, texte, PDF)
  plotting.py           échantillonnage NumPy, figures Plotly (interface) et Matplotlib (PDF)
  report.py             export PDF (ReportLab)
  analyzer.py           orchestrateur, numérotation des 15 sections
tests/test_engine.py    29 tests (polynôme, rationnelle, radicale, ln, exp, trig, valeur absolue, morceaux…)
```
Principe : tout est fondé sur une fonction **par morceaux** (les valeurs absolues sont d'abord découpées en morceaux),
donc une seule logique sert pour les fonctions ordinaires et les fonctions définies par morceaux.

## Exemples à tester
`x^3-3x+1` · `(x^2+1)/(x-1)` · `sqrt(x^2-1)` · `ln(x)/x` · `x*e^(-x)` · `e^x/(x-1)` · `|x^2-1|` · `ln(x^2-1)` ·
`sin(x)+cos(x)` avec intervalle `[0 ; 2*pi]` · `tan(x)` avec `[0 ; pi]` · morceaux : `x^2 ; x<1` / `2x-1 ; x>=1`.
Réciproque : `x^2-2x` avec I = `]-oo ; 1]` ; `x^2` avec `[-1 ; 1]` (l'application refuse : non injective).

## Garanties et limites (à lire)
- Les calculs viennent de SymPy ; les limites, dérivées et solutions sont **recontrôlées numériquement** (mpmath/NumPy).
  Si un contrôle échoue ou si SymPy ne conclut pas, l'application l'écrit (« non déterminé », « à contrôler ») au lieu de répondre.
- Les équations non résolubles exactement sont résolues **numériquement sur [-20 ; 20]** et marquées « approché » ;
  une solution double (tangente à l'axe) ou lointaine peut être manquée.
- Fonctions trigonométriques avec valeurs interdites périodiques (tan, 1/sin…) : **intervalle d'étude obligatoire**.
- Domaine réduit à des points isolés, expressions hors liste (parties entières, signe…) : refusés avec un message.
- Limites aux bornes : SymPy peut échouer sur des expressions exotiques ; la limite est alors déclarée non déterminée.
- Points d'inflexion : déclarés seulement si f est dérivable au point (sinon « à étudier »).
- Position relative à l'infini : déterminée par évaluation haute précision en trois points lointains.
- Réciproque : l'existence est démontrée par le théorème de la bijection ; la formule explicite n'est donnée que si SymPy
  la trouve (temps limité à 8 s) et que la vérification passe ; formules de type Cardan/Lambert écartées.
- Le texte pédagogique est standardisé : il reste à relire avec l'enseignant pour l'adapter aux habitudes de la classe.

## Créer l'application Windows (.exe)
Sur un PC Windows avec Python 3.10–3.12 : double-cliquez sur **`build_exe.bat`** (5 à 10 minutes, connexion internet nécessaire).
Résultat : `dist\Analyseur2BAC\Analyseur2BAC.exe`. Copiez **tout le dossier** `dist\Analyseur2BAC` (clé USB, autre PC) ;
au lancement, une fenêtre console s'ouvre et l'application apparaît dans le navigateur (laissez la console ouverte).
Sans compilation : `run_windows.bat`.
Remarque : Streamlit est une application web locale ; le .exe la lance et ouvre le navigateur, ce n'est pas une fenêtre native.
