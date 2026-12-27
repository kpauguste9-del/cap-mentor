# cap-mentor
Plateforme pour l'augmentation des compétences softskills des enseignants

## ACF Playground — coder un article scientifique en s'amusant

Prototype jouable (`index.html`, aucun build requis) qui répond à la question :
*existe-t-il un site pour coder et comprendre en jouant le code Python d'un article
scientifique, comme l'ACF (Aggregative Crowdsourced Forecasting) en crowdsourcing ?*

Constat : les ingrédients existaient séparément (Citizen Code Python et CodeCombat
pour le jeu ; DataCamp pour les exercices interactifs ; GitHub/Papers With Code pour
le code des papiers), mais pas combinés. Ce site les combine :

- **4 niveaux Python réels** (Pyodide dans le navigateur, aucun code envoyé à un serveur) :
  moyenne de la foule → pondération par fiabilité → fiabilité apprise depuis l'historique
  (erreur absolue moyenne) → agrégateur ACF complet (bornage 0,01–0,99, poids `1/(MAE+0,10)`),
  avec tests automatiques, indices, corrigés, XP et badges.
- **Tournoi final** : l'agrégateur codé par l'apprenant est évalué (score de Brier) face à
  la moyenne simple sur des événements générés aléatoirement.
- **Quiz** sur l'article source et **bonus** ACF « séries temporelles » (autocorrélation en Python pur),
  pour lever l'homonymie des trois « ACF » (Aggregative Crowdsourced Forecasting ;
  Auction-Based Crowdsourced FLML, logistique ; Autocorrelation Function).

### Lancer en local

```bash
python3 -m http.server 8000 --bind 0.0.0.0
# puis ouvrir http://localhost:8000
```

### Source scientifique

Gurney, Morstatter, Fuxman & Pynadath (2024), *Operational Collective Intelligence of
Humans and Machines*, HCII 2024 — <https://arxiv.org/abs/2402.13273>
(ACF : prévisions indépendantes + rationales, agrégées par un modèle qui pondère
chaque contributeur selon ses biais passés ; systèmes de référence : SAGE, MATRICS.)
