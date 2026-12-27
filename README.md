# cap-mentor
Plateforme pour l'augmentation des compétences softskills des enseignants

## ACF Playground — coder un article scientifique en s'amusant

Prototype jouable (`index.html`, aucun build requis) qui répond à la question :
*existe-t-il un site pour coder et comprendre en jouant le code Python d'un article
scientifique, comme l'ACF en crowdsourcing ?*

Constat : les ingrédients existaient séparément (Citizen Code Python et CodeCombat
pour le jeu ; DataCamp pour les exercices interactifs ; GitHub/Papers With Code pour
le code des papiers), mais pas combinés. Ce site les combine, autour du bon article :

### L'article : l'ACF chinois (logistique et enchères)

**Li, Yafei ; Li, Yifei ; Peng, Yun ; Fu, Xiaoyi ; Xu, Jianliang ; Xu, Mingliang (2024),
« Auction-Based Crowdsourced First and Last Mile Logistics »,
*IEEE Transactions on Mobile Computing*, 23(1), 180–193.**
DOI : [10.1109/TMC.2022.3219881](https://doi.org/10.1109/TMC.2022.3219881) —
auteurs affiliés à Zhengzhou University, Guangzhou University et Hong Kong Baptist University (Chine).

ACF = **Auction-based Crowdsourced FLML** : la plateforme affecte des colis clients
à ramasser (*first mile*) à des livreurs déjà en tournée de livraison (*last mile*),
selon capacité, emplacement et horaire, via une enchère inversée multi-attributs
**MRV (Multi-attribute Reverse Vickrey)**, dans le but de maximiser le bien-être
social plateforme + livreurs. L'article propose trois algorithmes d'affectation efficaces.

### Le jeu (Python réel via Pyodide, calcul local)

1. **Détour minimal** — distance de Manhattan et détour sur le trajet vers la station.
2. **Score MRV** — combiner prix, détour et préférence du livreur en une valeur comparable.
3. **Vickrey inversé** — le moins-disant gagne mais est payé au deuxième prix (vérité dominante).
4. **Affectation ACF** — gloutonne sous contrainte de capacité (bien-être social).

Plus : tournoi final (ton algorithme vs affectation aléatoire), quiz sur l'article,
indices et corrigés à chaque niveau, XP et badges.

> Version pédagogique simplifiée et lisible des idées de l'article (détour minimal,
> MRV, 2ᵉ prix, affectation efficace) ; les coefficients chiffrés du jeu sont un exemple.
> L'article IEEE complet (payant) détaille trois algorithmes et leurs preuves.

### Lancer en local

```bash
python3 -m http.server 8000 --bind 0.0.0.0
# puis ouvrir http://localhost:8000
```
