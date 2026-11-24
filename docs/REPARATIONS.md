# Réparations — les huit incidents de l'environnement

> **Ce fichier répond à une seule question** : « j'ai ce message, je tape quoi ? »
> Pour la mise en place complète, voir `docs/ENVIRONNEMENT.md`.
> Pour la vue d'ensemble en une page, voir le tableau §8 de `docs/ENVIRONNEMENT.md`.
>
> Chaque fiche suit le même plan : **symptôme exact → cause → commande → preuve
> que c'est réparé**. Les causes sont vérifiées dans les sources amont, pas
> supposées.

---

## 1. Des fichiers appartiennent à `root` et git est inutilisable

**Symptôme**

```
$ git status
error: unable to write new index file
$ ls -la
drwxr-xr-x 12 root root 4096 … vendor/
```

Ou, plus bruyant, quand l'outil tente de supprimer l'arborescence :

```
rm: cannot remove 'vendor/…': Permission denied     (des dizaines de lignes)
```

**Cause.** Les commandes `docker run` du script d'installation ne passaient pas
d'utilisateur. Par défaut, un conteneur tourne en `root` et écrit ses fichiers
en `root:root` sur un volume monté. Le dépôt appartient alors à deux
propriétaires, et git n'a plus le droit d'écrire son index.

**Commande**

```bash
bash scripts/reparer-proprietaire.sh
```

Le script refuse désormais de supprimer `.laravel-bootstrap/` s'il contient un
squelette complet : il le réutilise. Il rapportait auparavant trois états
(installé / complet mais resté dans `$TMP` / absent) avant d'agir.

**Preuve que l'incident ne reviendra pas.** Tous les `docker run` des scripts
passent par :

```bash
docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_HOME=/tmp/composer …
```

`verifier-apres-bootstrap.sh` étape 7 vérifie que **tout** appartient à
`$USER`.

**Ne jamais faire.** `sudo chown -R` à l'aveugle sur tout le dépôt avant
d'avoir identifié *quel* script a tourné en root : le problème revient au
prochain lancement.

---

## 2. Le script d'installation meurt à mi-chemin et laisse un squelette partiel

**Symptôme.** `mv: cannot stat '/tmp/cap-mentor-bootstrap/…'` puis un dépôt
à moitié peuplé, ou pire : un `trap` a supprimé le dossier téléchargé et il faut
tout re-télécharger.

**Cause.** Un `trap EXIT` nettoyait `$TMP` sans distinguer succès et échec. Et
le script ne savait pas repartir d'un état intermédiaire.

**Commande**

```bash
bash scripts/bootstrap-laravel.sh
```

Simplement le relancer. Le script :

- réutilise un `$TMP/artisan` déjà téléchargé au lieu de le reprendre ;
- ne nettoie `$TMP` qu'**après** la remontée réussie vers la racine ;
- refuse de démarrer si un fichier n'appartient pas à `$USER` ;
- sauvegarde puis restaure `.gitignore`, `README.md` et **`AGENTS.md`**.

**Preuve**

```bash
bash scripts/verifier-apres-bootstrap.sh     # 8 sections, toutes ✅
```

---

## 3. `AGENTS.md` a été écrasé par celui de Laravel

**Symptôme.** `wc -l AGENTS.md` renvoie 47 au lieu de 333. Le fichier commence
par `# Laravel Application` et non par `# AGENTS.md — Cap Mentor`.

**Cause.** Laravel 13 embarque son propre `AGENTS.md` à la racine. Le `mv` du
squelette écrase le nôtre — c'est un conflit de **nom**, pas de contenu.

**Commande**

```bash
git checkout -- AGENTS.md
```

**Vérification**

```bash
head -1 AGENTS.md        # doit afficher : # AGENTS.md — Cap Mentor
wc -l AGENTS.md          # doit afficher : 333
```

`bootstrap-laravel.sh` sauvegarde et restaure désormais ce fichier, aux côtés de
`README.md` et `.gitignore`. Et `verifier-apres-bootstrap.sh` étape 1 échoue si
le mot « Cap Mentor » a disparu.

**Variante dangereuse.** `CLAUDE.md` est un second fichier du même genre, mais
pire : il *demande* à l'agent de lancer `boost:install`, qui régénère
`AGENTS.md`. Il est neutralisé, et l'étape 4 du vérificateur le contrôle.

---

## 4. `FileNotFoundError: 'docker-compose.yml'` alors que Sail annonce un succès

**Symptôme**

```
2/3 Génération du docker-compose (pgsql + redis)
   INFO  Sail scaffolding installed successfully.
3/3 pgvector
FileNotFoundError: [Errno 2] No such file or directory: 'docker-compose.yml'
```

Le message d'erreur désigne un fichier absent, alors que Sail vient de dire
qu'il a réussi. **Les deux sont vrais.**

**Cause.** Depuis la version **1.71.0**, `sail:install` écrit dans
`compose.yaml`. Le code source de `InteractsWithDockerComposeServices` déclare :

```php
protected $composePaths = [
    'compose.yaml',        // ← nouveau défaut
    'compose.yml',
    'docker-compose.yaml',
    'docker-compose.yml',
];
```

Un script qui cherche `docker-compose.yml` en dur conclut à tort que
l'installation a échoué.

**Commande**

```bash
bash scripts/installer-sail.sh
```

Il détecte les quatre noms, dans l'ordre de Sail, et applique seulement l'étape
3/3 si les étapes 1 et 2 sont déjà faites.

**Preuve**

```bash
bash scripts/verifier-sail.sh
# 2. le service pgsql construit-il localement ?
#   ✅ pgsql utilise build: ./docker/pgsql
```

**Ne jamais faire.** Réécrire le YAML avec une regex multi-ligne. La première
tentative a produit `context:` à 6 espaces au lieu de 12 — YAML invalide, et
Sail refuse de démarrer avec une erreur illisible. Le patch vit dans
`scripts/lib/patch-compose-pgsql.py`, qui copie l'indentation de la ligne
remplacée.

---

## 5. `git pull` refuse : « Vos modifications locales … `.gitignore` »

**Symptôme**

```
error: Vos modifications locales aux fichiers suivants seraient écrasées par la fusion :
	.gitignore
Veuillez valider ou remiser vos modifications avant la fusion.
Abandon
```

**Cause.** Le `.gitignore` du modèle Laravel 13 contient la ligne `/.codex`. La
première version de `bootstrap-laravel.sh` **fusionnait** ce fichier ligne à
ligne avec le nôtre : la règle `/.codex` entrait donc dans un fichier versionné.
Conséquence invisible mais grave : git cessait de suivre `.codex/config.toml` —
la configuration Codex du projet.

**Commande**

```bash
git checkout -- .gitignore
git pull
```

**Preuve**

```bash
git check-ignore -v .codex/config.toml   # doit ne RIEN afficher
```

Le script **remplace** désormais le `.gitignore` de Laravel par le nôtre au lieu
de le compléter, et `verifier-apres-bootstrap.sh` étape 5 échoue si `/.codex`
est de retour.

---

## 6. `sail pest` échoue : Laravel 13 ne fournit pas Pest

**Symptôme**

```
$ ./vendor/bin/sail pest
Could not open input file: vendor/pestphp/pest/bin/pest
```

**Cause.** `laravel/laravel` branche 13.x ne déclare que `phpunit/phpunit` en
`require-dev`. Ni Pest, ni Breeze, ni Fortify.

**Commande**

```bash
bash scripts/installer-pest.sh
```

**Mais l'installation est un piège en trois couches.** Trois paquets s'excluent :

| Paquet | Exige / refuse |
|---|---|
| `laravel/pao` 1.1.6 (livré par Laravel 13) | Pest `>=4.6.3` |
| `pestphp/pest` 4.x | phpunit `^12.5.33`, **refuse** `>12.5.33` |
| `pestphp/pest` 5.x | phpunit `^13.4.7`, php `^8.4` |

Le projet avait phpunit **12.5.45** : aucune version de Pest 4 n'était
installable. `laravel/pao` n'est pas un intrus — c'est « agent-optimized output
for PHP testing tools », l'outil qui rend la sortie des tests lisible par Codex.
**On le garde.**

Second piège : `composer.json` déclarait à la racine
`"phpunit/phpunit": "^12.5.12"`. Composer peut faire monter un paquet
verrouillé, mais **pas violer une exigence écrite à la racine**. D'où
l'échec de `--with-all-dependencies` seul. Le script procède donc en deux temps :

```bash
./vendor/bin/sail composer require phpunit/phpunit:^13.0 --dev -W
./vendor/bin/sail composer require pestphp/pest:^5.0    --dev -W
```

**Preuve**

```bash
./vendor/bin/sail bin pest --version      # Pest Testing Framework 5.3.7
./vendor/bin/sail bin phpunit --version   # PHPUnit 13.4.7
```

---

## 7. `sail psql -c "CREATE EXTENSION …"` n'exécute rien

**Symptôme.** La commande rend la main sans erreur, `CREATE EXTENSION` n'est
jamais affiché — et l'extension reste absente. Pire : avec un `-c`, une invite
`psql` interactive s'ouvre.

**Cause.** Le binaire Sail v1.71.0 construit, pour `sail psql` :

```bash
ARGS+=(pgsql bash -c)
ARGS+=("PGPASSWORD=${PGPASSWORD} psql -U ${POSTGRES_USER} ${POSTGRES_DB}")
```

Tout argument ajouté après `sail psql` devient `$0`, `$1`, … pour ce `bash` —
**jamais une commande**. Vérification directe :

```
$ bash -c 'echo "argv0=$0"' -c 'CREATE EXTENSION …'
argv0=-c
```

**Commande**

```bash
bash scripts/activer-pgvector.sh
```

Le SQL passe par **stdin** vers `docker compose exec -T pgsql`, puis le script
relit `pg_extension` et refuse de conclure si l'image n'est pas pgvector.

**Preuve**

```
3. Verification
  ✅ extension vector 0.8.7 installee
```

---

## 8. `Sail is not running.`

**Symptôme**

```
$ ./vendor/bin/sail artisan db:show
Sail is not running.

You may Sail using the following commands: './vendor/bin/sail up' or './vendor/bin/sail up -d'
```

**Cause.** Les conteneurs sont arrêtés : veille de la machine, redémarrage, ou
`sail down`. Sail ne dit ni lequel manque ni pourquoi.

**Commande**

```bash
bash scripts/verifier-base.sh
```

Elle démarre ce qui manque, **attend `pg_isready`** (jusqu'à 120 s) au lieu de
rendre la main trop tôt, puis prouve la chaîne : version de `vector`, présence de
la base `testing`, `migrate:status`.

**Preuve**

```
Verdict
  ✅ Environnement opérationnel : PostgreSQL + pgvector + base de test
```

**Attention.** `Tests: 2 passed` ne prouve rien sur la base : les deux tests
livrés par Laravel (`true === true`, `GET /` sur `welcome.blade.php`) ne touchent
aucune table. Ils passent même quand PostgreSQL est éteint.

---

## Les cinq règles tirées de ces incidents

1. **Aucun nom de fichier en dur quand l'outil amont en choisit un**
   (`compose.yaml` vs `docker-compose.yml`).
2. **Jamais de regex multi-ligne sur du YAML** : on copie l'indentation.
3. **Un `trap` ne nettoie qu'après succès.** Un script doit être relançable.
4. **`docker run` sans `-u` empoisonne le dépôt.**
5. **Lire les contraintes amont avant de proposer une commande.** `laravel/pao`,
   Pest 4 et phpunit 12.5 se contredisaient : aucune commande simple ne pouvait
   marcher, et il fallait le prouver avant d'essayer.

## Les trois vérificateurs, en résumé

| Script | Question à laquelle il répond |
|---|---|
| `verifier-apres-bootstrap.sh` | le dépôt est-il sain ? (8 contrôles) |
| `verifier-sail.sh` | Sail est-il configuré **et** démarré ? |
| `verifier-base.sh` | PostgreSQL, pgvector et la base `testing` répondent-ils ? |

Tous sortent en 0 quand tout va bien, et affichent la commande de réparation
sinon. Tous sont relançables.
