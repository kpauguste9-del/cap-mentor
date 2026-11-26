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

## Indexation avec MinerU

La commande d'indexation accepte l'API locale **file-parse** de MinerU 4.x.
Installez MinerU selon sa documentation et lancez le serveur de parsing avec le
profil `standard`, puis son service `file-parse-server` sur un réseau privé.

```sh
mineru-kit api-server --host 127.0.0.1 --port 8000 --tier standard
```

Dans un deuxième terminal :

```sh
mineru-kit file-parse-server --api-url http://127.0.0.1:8000
```

Configurer `CAP_MENTOR_MINERU_URL=http://127.0.0.1:8003` lorsque PHP tourne
sur le même hôte. Si PHP tourne dans Docker, utiliser l’adresse du service sur
le réseau Docker privé. Appliquer les migrations, vider le cache de
configuration, puis relancer `cap-mentor:indexer-pdf` avec le PDF local et sa
référence de catalogue. PHP doit disposer de l'extension `zip`.
Quand `CAP_MENTOR_MINERU_URL` est vide, l'indexation existante utilise Poppler
et Tesseract.

Le connecteur consomme les blocs de texte et de formules du JSON structuré.
Les extraits MinerU acceptent un sous-ensemble de commandes LaTeX mathématiques.
Les images et figures autonomes ainsi que la séparation automatique du corrigé
restent à intégrer. Comparer la fiche à la page source avant distribution.

[API file-parse de MinerU](https://opendatalab.github.io/MinerU/usage/file_parse/)

### Conservation et réutilisation

Le connecteur demande les sorties `default` et `latex` dans le même appel.
Il conserve le ZIP complet (dont `document.tex`, le JSON et les éventuelles
images) sur le disque privé Laravel, par défaut dans
`storage/app/private/mineru/`. Le nom dépend de l’empreinte du PDF, de
l’URL MinerU et de `CAP_MENTOR_MINERU_REVISION`. Une réindexation avec les
mêmes paramètres relit le ZIP sans nouvel appel. Augmenter la révision après
un changement de modèle, de profil ou de version MinerU pour obtenir une
nouvelle archive. Le fichier LaTeX brut reste distinct de la fiche composée
par Cap Mentor.

### Mesurer le débit

Sur la machine où tourne MinerU, avec Python 3 et curl, utiliser deux ou
plusieurs PDF représentatifs :

```sh
python3 scripts/mesurer-debit-mineru.py sujet-texte.pdf sujet-scan.pdf
```

Le script préchauffe MinerU, puis envoie le même lot avec un et deux appels
simultanés. Il affiche le temps, le débit et l’égalité du Markdown entre les
deux passages. Il appelle l’API directement et contourne la réutilisation des
archives côté Laravel. Pour mesurer la mémoire pendant le test, observer le
processus MinerU ou utiliser `docker stats` si MinerU tourne en conteneur.
L’égalité du Markdown mesure la stabilité entre les deux essais. La fidélité
des formules se vérifie visuellement sur les épreuves sources.

## Passerelle LiteLLM

Laravel peut appeler une passerelle compatible OpenAI. Dans le fichier
d’environnement de Laravel, définir l’URL de base (terminée par `/v1`),
la clé d’accès au proxy et l’alias déclaré dans le proxy :

```dotenv
CAP_MENTOR_AI_BASE_URL=http://litellm:4000/v1
CAP_MENTOR_AI_MODEL=cap-mentor-chat
CAP_MENTOR_AI_KEY=cle-du-proxy
```

Remplacer `litellm` par le nom accessible depuis le worker Laravel.
Conserver les clés Gemini et Mistral côté LiteLLM. Vider le cache Laravel
et redémarrer les workers après le changement. Le proxy doit préserver les
réponses JSON structurées. Vérifier le basculement sur une erreur 503 du
modèle principal avec le second modèle réellement configuré.
