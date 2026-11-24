# Le manuel de réparation, en PDF

| Fichier | Rôle |
|---|---|
| `manuel-reparations.tex` | **la source** : le document en LaTeX |
| `compiler.py` | compose le PDF à partir du `.tex` |
| `Cap-Mentor-Manuel-Reparations.pdf` | le PDF livré |

## Pourquoi un compilateur maison

Cette machine n'a ni `pdflatex`, ni `xelatex`, ni `tectonic`, et `apt` refuse
l'installation. `reportlab` est disponible sur PyPI.

`compiler.py` n'est **pas** un compilateur LaTeX : c'est un traducteur pour ce
document précis. Il échoue bruyamment si le `.tex` emploie une macro qu'il ne
connaît pas, et refuse de produire un PDF contenant un antislash résiduel —
mieux vaut une erreur qu'un document silencieusement faux.

```bash
python3 -m venv /tmp/v2 && /tmp/v2/bin/pip install reportlab
/tmp/v2/bin/python docs/latex/compiler.py
```

## Quand une vraie distribution TeX sera disponible

Le `.tex` est du LaTeX standard (`article`, `babel` français, `booktabs`). Il
suffira de :

```bash
cd docs/latex && pdflatex manuel-reparations.tex && pdflatex manuel-reparations.tex
```

et `compiler.py` deviendra inutile. **La source de vérité reste le `.tex`** : on
corrige le `.tex`, jamais le PDF.
