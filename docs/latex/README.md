# Les trois documents, en PDF

| Fichier | Rôle |
|---|---|
| `manuel-reparations.tex` | **la source** du manuel de dépannage |
| `regles-dev.tex` | **la source** des 14 règles |
| `prompts-ia.tex` | **la source** des 4 prompts IA |
| `compiler.py` | compose les PDF à partir des `.tex` |
| `Cap-Mentor-Manuel-Reparations.pdf` | le PDF livré (5 pages) |
| `Cap-Mentor-Regles-Dev.pdf` | le PDF livré (4 pages) |
| `Cap-Mentor-Prompts-IA.pdf` | le PDF livré (4 pages) |

Sources Markdown correspondantes : `docs/REPARATIONS.md`, `docs/REGLES-DEV.md`,
`docs/PROMPTS-IA.md`. **Ce sont elles qui font foi** ; les `.tex` en sont la
version imprimable.

## Composer

```bash
python3 -m venv /tmp/v2
/tmp/v2/bin/pip install reportlab pymupdf
/tmp/v2/bin/python docs/latex/compiler.py              # les trois
/tmp/v2/bin/python docs/latex/compiler.py regles       # un seul
```

Clés disponibles : `reparations`, `regles`, `prompts`.

## Pourquoi un compilateur maison

Cette machine n'a ni `pdflatex`, ni `xelatex`, ni `tectonic`, et `apt` refuse
l'installation. `reportlab` est disponible sur PyPI.

`compiler.py` n'est **pas** un compilateur LaTeX : c'est un traducteur pour ces
documents précis. Il échoue bruyamment plutôt que de produire un PDF faux :

- une macro inconnue → `SystemExit` avec son nom ;
- un `$…$` non traduit → `SystemExit` (une formule sortait en clair) ;
- un antislash résiduel → `SystemExit` (du LaTeX brut dans le PDF) ;
- un titre est lu depuis `\title{}`, jamais codé en dur : c'est ce qui avait
  produit un PDF « règles » au contenu de manuel.

## Vérifier après composition

Le texte extrait ne suffit pas — un PDF peut être valide au texte et illisible à
l'écran. Trois contrôles, à refaire à chaque modification :

```bash
/tmp/v2/bin/python - <<'PY'
import pymupdf
d = pymupdf.open('docs/latex/Cap-Mentor-Regles-Dev.pdf')
d[0].get_pixmap(dpi=95).save('/tmp/p1.png')   # 1. regarder chaque page
marge = 595.28 - 20 * 72 / 25.4
print([s['text'] for p in d for b in p.get_text('dict')['blocks']
       for l in b.get('lines', []) for s in l['spans'] if s['bbox'][2] > marge + 1])
PY
```

1. **Regarder** chaque page en image (les trous de justification, les titres
   orphelins et les tableaux écrasés ne se voient pas dans le texte) ;
2. vérifier qu'aucun passage ne dépasse la marge droite ;
3. vérifier qu'aucun marqueur interne (`@@`, `\cmd`) ni `$` ne subsiste.

## Quand une vraie distribution TeX sera disponible

Les trois `.tex` sont du LaTeX standard (`article`, `babel` français,
`booktabs`). Il suffira de :

```bash
cd docs/latex
for f in manuel-reparations regles-dev prompts-ia; do pdflatex "$f.tex"; pdflatex "$f.tex"; done
```

et `compiler.py` deviendra inutile. **La source de vérité reste le `.tex`** : on
corrige le `.tex`, jamais le PDF.
