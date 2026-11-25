# Pilote Cap Mentor

Le parcours **/cap-mentor** utilise les comptes Laravel existants. La préparation
pédagogique et la recherche sont exécutées par la file Laravel. La réponse peut
servir de contexte à une révision. Les demandes appartiennent à leur auteur.
Pour le pilote, provisionner les comptes via le processus interne du projet.

## Démarrage local

Utiliser Sail et les procédures de `docs/ENVIRONNEMENT.md`. Appliquer les
migrations, générer la clé Laravel, puis lancer le worker. Le délai de
réservation de la file doit être supérieur au délai d'exécution du worker.

```sh
./vendor/bin/sail artisan migrate
./vendor/bin/sail artisan queue:work --timeout=85 --tries=1
```

Configurer `CAP_MENTOR_AI_KEY` dans le fichier d'environnement local et
`CAP_MENTOR_AI_MODEL` si nécessaire. Ce pilote appelle l'API OpenAI. Les
connexions et essais automatisés utilisent des réponses simulées. Réserver le
pilote aux données pédagogiques non nominatives. L'export d'observations,
lorsqu'il est activé, doit provenir d'un opérateur autorisé.

Configurer `CAP_MENTOR_OBSERVER_CREDENTIAL` avec le code confirmé du certificat,
puis `CAP_MENTOR_OBSERVATION_EXPORT` avec le chemin privé d'un tableau JSON.
Chaque observation porte `id`, `teacher` (l'identifiant Laravel en chaîne),
`status`, `observed_at`, `rubric_version`, `certificate` (code sous
`credential`, statut, dates `valid_from` et `valid_through`) et `criteria`
(`label`, `score`, `max_score`). Les statuts attendus sont `approved`
et `verified`. Les dates sont au format ISO AAAA-MM-JJ. L'opérateur
atteste la validation en amont.

## Banque marocaine

Extraire `donnees/epreuves.csv` du kit dans le stockage privé et importer
avec `php artisan cap-mentor:importer chemin/epreuves.csv`. Le catalogue
reçu renvoie à des épreuves externes. Constituer un lot local de PDF autorisés
et vérifier que chaque fichier correspond à sa référence avant indexation.

Exécuter `php artisan cap-mentor:indexer-lot chemin/manifest.json` depuis
un environnement PHP doté de Poppler et de Tesseract avec les langues
`fra` et `ara`. Le manifeste associe l'identifiant de référence au chemin
du document. Un fichier peut aussi être indexé avec
`cap-mentor:indexer-pdf REFERENCE fichier.pdf`. Les extraits sont découpés sur
des marqueurs d'exercice, avec un repli par page. L'indexation remplace
transactionnellement les extraits précédents du PDF. Le pilote lit jusqu'à
100 pages et stocke les références par page. Les schémas, les corrigés et
les formules numérisées nécessitent encore un contrôle sur le corpus réel.

Le chat distingue un extrait indexé d'une référence au catalogue. Le tri
combine les mots-clés et un reclassement par le modèle sur les candidats
retournés. La recherche vectorielle et l'ingestion continue restent à intégrer.

## Générer une fiche LaTeX

Depuis la conversation, sélectionner les exercices et télécharger la fiche
`.tex`. Les textes issus de la recherche sont échappés. Les deux modèles
chargent le français et le package correspondant au niveau.

```sh
docker build -t cap-mentor-texlive docker/texlive
bash docker/texlive/compiler.sh fiche.tex fiche.pdf
```

Lancer le compilateur côté opérateur, avec Docker. Il compile sans réseau,
sans shell-escape et avec un dossier de travail isolé. La génération PDF
depuis le navigateur et le corrigé séparé demandent une intégration de
compilation dédiée.

## Contrôles

Exécuter la suite Laravel et Pint avant la revue. Vérifier en complément
les deux modèles sous `resources/latex`, un PDF texte, un scan et les
cas pédagogiques de référence. La qualité du classement réel dépend de
l'échantillon d'épreuves, du modèle configuré et de la validation pédagogique.
