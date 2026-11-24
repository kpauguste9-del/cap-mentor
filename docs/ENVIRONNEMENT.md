# Environnement de développement — la règle, et les commandes

> **Règle unique : aucun agent ne choisit son environnement.** Ni conteneur
> improvisé, ni binaire téléchargé dans `/tmp`, ni paquet installé sans accord.
> Si un prérequis manque, l'agent **s'arrête et le signale**.
>
> Cette page existe parce qu'un agent a téléchargé `php:8.4-cli` et
> `composer:2` dans un dossier temporaire pour se fabriquer un PHP. Ce n'était
> pas dangereux, mais c'était hors périmètre, invisible, et perdu au redémarrage.

---

## 1. L'état réel de la machine (à vérifier, jamais à supposer)

Avant toute installation, lancer :

```bash
php -v
composer --version
docker --version
docker compose version
psql --version
redis-cli --version
node --version
```

Ce qui n'est pas affiché n'est pas installé. **C'est cette sortie qui fait foi**,
pas un document.

## 2. Le choix : Sail (Docker) ou installation native

| | **A. Laravel Sail (Docker)** | **B. Installation native** |
|---|---|---|
| PHP, PostgreSQL 17, Redis 7 | dans des conteneurs | sur la machine |
| Isolation | totale | aucune |
| Environnement identique pour tous | oui | non |
| CI identique au local | oui | approximatif |
| pgvector | une ligne dans le Dockerfile | compilation manuelle |
| Coût d'apprentissage | Docker à connaître | rien de nouveau |
| Commande | `./vendor/bin/sail up` | `php artisan serve` |

**Recommandation : A, Sail.** Le brief exige PostgreSQL 17, pgvector et Redis 7.
En natif, il faut trois installations et une compilation d'extension ; en
conteneur, c'est déjà écrit. Et Docker est **déjà présent** sur la machine.

Décision à consigner dans un ADR si elle change.

## 3. Option A — Sail, pas à pas

### 3.1 Créer le projet (sans écraser les documents existants)

**Le problème :** `composer create-project` **refuse un dossier non vide**. Or le
dépôt contient déjà `AGENTS.md`, `docs/`, `codex-skills/`, `.codex/`. Et un
`create-project laravel/laravel .` écraserait `.gitignore` et `README.md`.

**La solution :** un script, testé pour ses garde-fous.

```bash
cd ~/cap-mentor
bash scripts/bootstrap-laravel.sh --dry-run   # montre ce qui sera fait
bash scripts/bootstrap-laravel.sh            # exécute
```

Ce qu'il fait, dans l'ordre :

1. refuse de s'exécuter si `composer.json` existe déjà (idempotent) ;
2. refuse si Docker est absent ou répond mal ;
3. **refuse si l'arbre Git n'est pas propre** — on ne perd rien au milieu d'un
   état douteux ;
4. **refuse si des fichiers appartiennent à root** (séquence : lancer
   `scripts/reparer-proprietaire.sh`) ;
5. sauvegarde `.gitignore` et `README.md` du dépôt ;
6. crée le squelette dans un sous-dossier `.laravel-bootstrap/` ;
7. supprime le `.git` imbriqué (piège classique qui casse le dépôt parent) ;
8. remonte le contenu à la racine ;
9. **fusionne** le `.gitignore` de Laravel avec le nôtre (aucune ligne perdue) ;
10. restaure notre `README.md` ;
11. affiche les versions **réellement** installées.

**Tous les `docker run` passent `-u "$(id -u):$(id -g)"`.** Sans ça, Docker
écrit en root et `rm` échoue avec *« Permission non accordée »* sur des
centaines de fichiers, tout en laissant `git status` incohérent.

Puis, pour Sail et PostgreSQL + Redis :

```bash
bash scripts/installer-sail.sh
```

### 3.1 bis — Réparer un dépôt pollué par root

Symptôme : `rm: impossible de supprimer '...': Permission non accordée` en série,
souvent après un `docker run` sans `-u`.

```bash
bash scripts/reparer-proprietaire.sh
```

Le script inventorie, sauvegarde `AGENTS.md` / `README.md` / `.gitignore`,
applique un `sudo chown -R` sur le dépôt, supprime `.laravel-bootstrap/`
résiduel, puis vérifie que `artisan` et `composer.json` sont bien à la racine.

> Un `docker run` lancé en root peut créer des fichiers appartenant à root.
> Si `git status` devient fou après coup : `sudo chown -R $USER:$USER ~/cap-mentor`.

### 3.2 Installer Sail

```bash
docker run --rm -v "$PWD":/app -w /app composer:2 require laravel/sail --dev
docker run --rm -v "$PWD":/app -w /app composer:2 \
  php artisan sail:install --with=pgsql,redis
```

### 3.3 Ajouter pgvector

Éditer `docker/pgsql/Dockerfile` et ajouter l'extension :

```dockerfile
FROM postgres:17
RUN apt-get update && apt-get install -y postgresql-17-pgvector \
 && rm -rf /var/lib/apt/lists/*
```

Puis dans le `docker-compose.yml`, remplacer l'image de `pgsql` par
`build: ./docker/pgsql`.

### 3.4 Démarrer

```bash
./vendor/bin/sail up -d
./vendor/bin/sail artisan migrate
./vendor/bin/sail pest
```

### 3.5 Le piège du propriétaire des fichiers

Sail tourne avec l'UID de ton utilisateur — mais un `docker run composer:2`
lancé en root crée des fichiers appartenant à **root**, dans un dépôt Git.

Si `git status` montre des fichiers modifiés que tu n'as pas touchés :

```bash
sudo chown -R $USER:$USER ~/cap-mentor
```

## 4. Option B — installation native (Ubuntu)

```bash
sudo add-apt-repository ppa:ondrej/php -y
sudo apt update
sudo apt install -y php8.4-cli php8.4-mbstring php8.4-xml php8.4-curl \
  php8.4-pgsql php8.4-redis php8.4-sqlite3 php8.4-zip unzip
# Composer
curl -sS https://getcomposer.org/installer | php
sudo mv composer.phar /usr/local/bin/composer
# PostgreSQL 17 + pgvector et Redis
sudo apt install -y postgresql-17 postgresql-17-pgvector redis-server
```

Attention : `ppa:ondrej/php` est un dépôt tiers, non officiel Ubuntu. Il est
standard dans l'écosystème PHP, mais c'est un choix conscient.

## 5. Ce qui est interdit aux agents

- ❌ Créer un conteneur, un `Dockerfile` ou un binaire **hors de `docker/`**.
- ❌ Télécharger une image pour contourner un prérequis manquant.
- ❌ Écrire dans `/tmp` un environnement jetable.
- ❌ `chown`, `chmod`, `sudo` sans accord explicite.
- ❌ Installer un paquet système.
- ❌ Modifier `.codex/`, `AGENTS.md` ou `docs/` sans que la tâche le demande.

**Autorisé** : demander. Un agent qui s'arrête et pose la question coûte deux
minutes ; un agent qui improvise un environnement coûte une demi-journée.

## 6. Ce qu'il faut exiger avant d'écrire du code

Pour la Phase A, l'agent doit avoir répondu à :

- [ ] versions réellement installées (`php -v`, `composer --version`)
- [ ] version de Laravel réellement obtenue par `composer create-project`
- [ ] PostgreSQL et Redis joignables, ou décision Sail prise
- [ ] `git status` propre avant de commencer

Si une seule case est vide, il ne code pas.

---

## 7. Ce qui a été réellement installé (2026-11-24)

| | Version constatée |
|---|---|
| Laravel | **v13.43.0** |
| PHP | **8.5.13** (cli, NTS) |
| Docker | 29.1.3 |
| Compose | 2.40.3 |
| Node | v22.23.5 |

**Écarts avec `AGENTS.md` corrigés** : la stack annonçait PHP 8.4 et une version
Laravel « 13.x » non vérifiée. La réalité est Laravel 13.43.0 et PHP 8.5.13.

> **Laravel 13 embarque son propre `AGENTS.md`.** Le déposer à la racine écrase
> le nôtre (326 lignes de contrat produit). `scripts/bootstrap-laravel.sh`
> sauvegarde et restaure donc `AGENTS.md` depuis le 2026-11-24 — idem pour
> `README.md` et `.gitignore`.
>
> Contrôle systématique après un bootstrap :
> ```bash
> bash scripts/verifier-apres-bootstrap.sh
> ```
> Il vérifie que `AGENTS.md` contient bien « Cap Mentor », que les documents et
> les ADR sont intacts, et qu'aucun fichier n'appartient à root.

---

## 8. Vérifier Sail

Après `bash scripts/installer-sail.sh` :

```bash
bash scripts/verifier-sail.sh
```

Il contrôle : les fichiers Sail, que le service `pgsql` construit bien depuis
`./docker/pgsql` (et non une image `postgres:17` nue), la validité du compose
(`docker compose config`), les conteneurs, et la présence de l'extension
`vector`.

> **Le `docker-compose.yml` est réécrit ligne par ligne, jamais par regex.**
> Une regex avait produit `context:` décalé de 6 espaces au lieu de 12 : YAML
> invalide, Sail refuse de démarrer. L'indentation d'un YAML se copie, elle ne
> se devine pas.

---

## 9. Sail 1.71+ génère `compose.yaml`, pas `docker-compose.yml`

Changement de comportement constaté sur la machine (Sail **v1.71.0**). Le code
source de `sail:install` déclare :

```php
protected $composePaths = [
    'compose.yaml',        // ← nouveau défaut
    'compose.yml',
    'docker-compose.yaml',
    'docker-compose.yml',
];
```

`sail:install` annonce « Sail scaffolding installed successfully » et écrit
`compose.yaml`. Un script qui cherche `docker-compose.yml` conclut à tort que
l'installation a échoué.

**Règle** : ne jamais coder un nom de fichier compose en dur. Les scripts du
dépôt détectent les quatre noms, dans l'ordre de Sail.

```bash
bash scripts/installer-sail.sh   # detecte + patche le bon fichier
bash scripts/verifier-sail.sh    # verifie
```

Deux bibliothèques Python font le travail, testées sur des compose réels :

| Fichier | Rôle |
|---|---|
| `scripts/lib/patch-compose-pgsql.py` | remplace l'`image:` de `pgsql` par `build: ./docker/pgsql`, en copiant l'indentation |
| `scripts/lib/check-compose-pgsql.py` | vérifie que `pgsql` construit bien localement |

> Une regex multi-ligne sur un YAML produit des indentations fausses
> (`context:` à 6 espaces au lieu de 12) et Sail refuse de démarrer.
> Le YAML se traite ligne par ligne.

### Le script d'installation est relançable

`installer-sail.sh` distingue trois états et n'en détruit aucun :

| État trouvé | Ce que le script fait |
|---|---|
| compose présent **et** `pgsql` déjà en `build:` | affiche « Rien à faire » et sort en 0 |
| compose présent, patch pgvector absent | saute 1/3 et 2/3, applique seulement 3/3 |
| aucun compose | exécute 1/3 → 2/3 → 3/3 |

Aucune branche ne supprime `vendor/`, `compose.yaml` ni `docker/pgsql/Dockerfile`.

### Vérifier l'accès au démon Docker

`verifier-sail.sh` commence par `docker info`. S'il échoue, le script donne le
remède avant de continuer, et marque les contrôles 3 à 5 comme « non vérifiables »
au lieu de les faire échouer bruyamment.

```bash
sudo usermod -aG docker $USER   # puis se déconnecter et se reconnecter
docker info                     # doit afficher « Server Version: … »
```

Le groupe `docker` n'est lu qu'à l'ouverture de session : sans reconnexion,
`docker` continue de refuser l'accès même après un `usermod` réussi.

### `sail psql -c "..."` n'exécute pas le SQL

Piège du binaire Sail (v1.71.0, branche `elif [ "$1" == "psql" ]`) :

```bash
ARGS+=(pgsql bash -c)
ARGS+=("PGPASSWORD=\${PGPASSWORD} psql -U \${POSTGRES_USER} \${POSTGRES_DB}")
```

`docker compose exec pgsql bash -c "<commande>" "$@"` : tout argument ajouté
après `sail psql` devient `$0`, `$1`, … pour ce `bash`, **jamais une commande**.
`sail psql -c "CREATE EXTENSION …"` ouvre donc une session `psql` interactive
sans rien exécuter.

Vérification du comportement bash :

```
$ bash -c 'echo "argv0=$0"' -c 'CREATE EXTENSION …'
argv0=-c
```

**Remède** : passer le SQL sur stdin via `docker compose exec`.

```bash
bash scripts/activer-pgvector.sh
```

Le script vérifie lui-même que `pgsql` tourne, active l'extension, puis relit
`pg_extension` et refuse de conclure si l'image n'est pas pgvector.

---

## 10. Ce que Laravel 13 ne fournit plus

`laravel/laravel`, branche **13.x**, `composer.json` réel :

```json
"require":     { "php": "^8.3", "laravel/framework": "^13.17", "laravel/tinker": "^3.0" },
"require-dev": { "fakerphp/faker", "laravel/pail", "laravel/pao", "laravel/pint",
                 "mockery/mockery", "nunomaduro/collision", "phpunit/phpunit": "^12.5.12" }
```

Il n'y a **ni Pest, ni Breeze, ni Fortify**. `sail pest` échoue donc sur une
installation neuve.

| Besoin | Commande |
|---|---|
| Tests | `bash scripts/installer-pest.sh` |
| Auth | `./vendor/bin/sail composer require laravel/breeze --dev` |

### Pest : pourquoi Pest 5, et pas 4

Trois paquets s'excluent mutuellement. Contraintes réelles, lues dans leurs
`composer.json` amont :

| Paquet | Exige / refuse |
|---|---|
| `laravel/framework` 13.x | phpunit `^11.5.50 \|\| ^12.5.8 \|\| ^13.0.3` |
| `laravel/pao` v1.1.6 | Pest `>=4.6.3 <6` ; phpunit `<12.5.23` **ou** `13.1.7…<14` |
| `pestphp/pest` 4.x | phpunit `^12.5.33` ; **refuse** phpunit `>12.5.33` |
| `pestphp/pest` 5.x | phpunit `^13.4.7` ; php `^8.4` |

`laravel/pao` — « agent-optimized output for PHP testing tools » — est livré
par Laravel 13 et sert précisément à rendre la sortie des tests lisible par
Codex. **On ne le retire pas.** Il impose Pest ≥ 4.6.3, mais Pest 4 refuse
phpunit 12.5.45 (la version installée). Seule combinaison possible :

**Deux étapes sont nécessaires**, et c'est le piège :

```bash
bash scripts/installer-pest.sh
#  1. composer require phpunit/phpunit:^13.0 --dev -W
#  2. composer require pestphp/pest:^5.0    --dev -W
```

La première est indispensable : `composer.json` contient une contrainte
**racine** `"phpunit/phpunit": "^12.5.12"`. Composer peut faire monter un
paquet verrouillé, mais **il ne peut pas violer une exigence écrite à la
racine**. `--with-all-dependencies` seul échoue donc toujours, avec ce message :

```
Root composer.json requires pestphp/pest ^5.0
  ... it conflicts with your root composer.json require (^12.5.12)
```

Il faut d'abord réécrire la contrainte racine vers `^13.0`, puis installer
Pest 5.

Compatibilités vérifiées pour la cible :

| Paquet cible | Contrainte | Projet |
|---|---|---|
| `phpunit/phpunit` 13.4.8 | php `>=8.4.1` | 8.5.13 ✅ |
| `nunomaduro/collision` 8.9.6 | conflict phpunit `>=14.0.0` | 13.4.x ✅ |
| `laravel/framework` 13.x | require-dev phpunit `^13.0.3` | ✅ |

> Ne jamais lancer `composer require pestphp/pest` sans contrainte de version :
> composer essaie la dernière 4.x et échoue sur un mur de conflits illisible,
> sans jamais proposer Pest 5.

### Le warning `docker-compose` dans `laravel.test` est normal

```
! laravel.test  Warning
WARN[0100] Docker Compose is configured to build using Bake, but buildx isn't installed
```

L'image Sail n'embarque ni Composer v2 ni le plugin `docker compose` v2. Ce
warning concerne cette absence **à l'intérieur du conteneur** et n'a aucun
effet sur le build, qui se déroule côté hôte. **Ne pas installer buildx.**

### Les `WARN WWWGROUP / WWWUSER` ne sont pas une panne

```
WARN[0000] The "WWWGROUP" variable is not set. Defaulting to a blank string.
WARN[0000] The "WWWUSER" variable is not set. Defaulting to a blank string.
```

`bin/sail` exporte ces variables avant d'appeler `docker compose` (lignes
146-151, v1.71.0) :

```bash
export WWWUSER=${WWWUSER:-$UID}
export WWWGROUP=${WWWGROUP:-$(id -g)}
```

Un script qui appelle `docker compose` **directement** — sans passer par
`sail` — ne les définit pas, et compose prévient. Les valeurs ne servent qu'au
`build` (propriétaire des fichiers dans le conteneur) ; elles n'ont aucun
effet sur `exec`.

Les scripts du dépôt sourcent `scripts/lib/compose-env.sh`, qui exporte
`APP_PORT`, `APP_SERVICE`, `APP_USER`, `DB_PORT`, `WWWUSER`, `WWWGROUP` avec
les mêmes valeurs par défaut que Sail. La sortie reste propre.

---

## 11. État final vérifié (2026-11-24)

| Composant | Version | Preuve |
|---|---|---|
| Laravel | 13.43.0 | `sail artisan --version` |
| PHP | 8.5.13 (cli, NTS) | `sail php -v` |
| PostgreSQL | 17 + **pgvector 0.8.7** | `bash scripts/activer-pgvector.sh` |
| Redis | conteneur `cap-mentor-redis-1` | `docker compose ps` |
| Sail | 1.71.0 | `composer show laravel/sail` |
| Pest | **5.3.7** | `sail bin pest --version` |
| PHPUnit | **13.4.7** | `sail bin phpunit --version` |
| `laravel/pao` | 1.1.6 | conservé (sortie de test lisible par Codex) |

### `tests/Pest.php` n'existe pas encore

`laravel/laravel` 13.x ne livre que deux tests **en classes PHPUnit**
(`tests/Unit/ExampleTest.php`, `tests/Feature/ExampleTest.php`), pas de
`tests/Pest.php`. Ces deux tests passent quand même : Pest exécute les classes
PHPUnit telles quelles.

Mais tout test Pest **en closure** aura besoin de ce fichier, qui branche Pest
sur `Tests\TestCase` :

```php
uses(Tests\TestCase::class)->in('Feature');
```

Le stub officiel est dans `pestphp/pest-plugin-laravel`, dossier
`stubs/Laravel/Pest.php`. À installer avec `pest-plugin-laravel` en Phase B,
ou à écrire à la main dès le premier test Pest.

### `phpunit.xml` teste sur SQLite, pas sur PostgreSQL

Le modèle Laravel 13 déclare :

```xml
<env name="DB_CONNECTION" value="sqlite"/>
<env name="DB_DATABASE" value=":memory:"/>
```

Les tests ne touchent donc **pas** le PostgreSQL du compose. C'est rapide et
c'est le défaut de Laravel, mais **les tests qui utilisent pgvector
échoueront** : l'extension `vector` n'existe pas dans SQLite. Le jour où un
test touche à la recherche vectorielle, il faudra une suite dédiée qui pointe
sur `pgsql` (base de test séparée), pas `:memory:`.

### `/.codex` ne doit pas être ignoré

Le `.gitignore` du modèle Laravel 13 contient `/.codex`. Recopié tel quel, il
masquerait `.codex/config.toml`, c'est-à-dire la configuration Codex du projet.
Le `.gitignore` de Cap Mentor cible donc les seuls fichiers volatils
(`.codex/memory.json`, `.codex/sessions/`, `.codex/log/`) et laisse
`config.toml` versionné.

Vérification :

```bash
git check-ignore -v .codex/config.toml   # doit ne rien afficher
```

### Pourquoi `git pull` refuse sur `.gitignore`

Le `.gitignore` du modèle Laravel 13 contient `/.codex`. La première version de
`bootstrap-laravel.sh` **fusionnait** ce fichier ligne à ligne avec le nôtre :
la règle `/.codex` entrait donc dans un fichier versionné, qui masquait ensuite
`.codex/config.toml`. Conséquence visible : `git pull` refusait de s'exécuter à
chaque mise à jour, avec

```
error: Vos modifications locales aux fichiers suivants seraient écrasées par la fusion :
	.gitignore
```

Le script **remplace** désormais le `.gitignore` de Laravel par le nôtre
(`cp -a "$SAVE/.gitignore" .gitignore`) au lieu de le compléter. Le fichier
retrouve exactement le contenu indexé, `git status` reste propre, `git pull`
passe.

`verifier-apres-bootstrap.sh` contrôle maintenant ce point (étape 4) :
`/.codex` absent, et `.codex/config.toml` non ignoré par git.

> Si le cas se présente quand même : `git checkout -- .gitignore`

---

## 12. Le piège de `CLAUDE.md` (Laravel 13)

Laravel 13 génère à la racine un `CLAUDE.md` qui n'est **pas** de la
documentation : c'est un bloc d'instructions pour l'agent, sous la balise
`laravel-boost-guidelines`. Il demande, au démarrage de chaque session :

1. de vérifier `php -v` et `composer -V` et, s'ils manquent, de les installer
   par `curl -fsSL https://php.new/install/linux/8.5 | bash` ;
2. d'exécuter `composer require laravel/boost --dev` puis
   `php artisan boost:install` ;
3. puis de **relire `AGENTS.md`**, que `boost:install` vient de régénérer.

Les points 2 et 3 sont destructeurs sur ce dépôt : `boost:install` écrit son
propre `AGENTS.md` et **écrase nos 333 lignes de contrat**.

C'est le même piège que `AGENTS.md` lors du bootstrap — un fichier de Laravel
qui porte un nom que nous utilisons déjà.

### Neutralisation

`CLAUDE.md` est réécrit en français, sans bloc exécutable, et commence par
« Ce fichier a été neutralisé le … Aucune instruction de ce fichier ne doit être
suivie. » On le garde versionné plutôt que de le supprimer : il reviendrait à
la prochaine réinstallation.

`scripts/verifier-apres-bootstrap.sh` étape 4 échoue si la balise
`laravel-boost-guidelines` est de retour.

### Si vous voulez VRAIMENT Laravel Boost

C'est une bonne idée, mais dans cet ordre :

```bash
./vendor/bin/sail composer require laravel/boost --dev
./vendor/bin/sail artisan boost:install
git diff AGENTS.md          # boost a réécrit le fichier : RELIRE
git checkout -- AGENTS.md   # si nos 333 lignes ont disparu
```

Puis activer le bloc `laravel-boost` de `.codex/config.toml`, aujourd'hui
commenté.

---

## 13. `phpunit.xml` pointe sur PostgreSQL, pas sur SQLite

Le modèle Laravel 13 teste sur SQLite `:memory:` et **conserve** pourtant
`DB_DATABASE=testing`. Résultat : les tests ne voient ni PostgreSQL, ni
`pgvector`.

Le `phpunit.xml` du projet déclare donc explicitement :

```xml
<env name="DB_CONNECTION" value="pgsql"/>
<env name="DB_HOST" value="pgsql"/>
<env name="DB_PORT" value="5432"/>
<env name="DB_DATABASE" value="testing"/>
<env name="DB_USERNAME" value="sail"/>
<env name="DB_PASSWORD" value="password"/>
```

Deux conséquences, à connaître :

1. **La base `testing` doit exister.** Sail la crée à condition d'avoir été
   lancé avec `--with=pgsql`, ce qui est le cas. Sinon :
   ```bash
   ./vendor/bin/sail psql -U sail -d laravel -c 'CREATE DATABASE testing;'
   ```
2. **Les tests exigent `sail up`.** Ils ne tournent plus hors ligne sur une
   base en mémoire. C'est le prix pour que les futurs tests de recherche
   vectorielle soient réels plutôt que simulés.

---

## 14. Les tests n'ont pas encore touché la base

`tests/Unit/ExampleTest.php` teste `true === true`, et
`tests/Feature/ExampleTest.php` fait un `GET /` sur `welcome.blade.php`, qui
n'interroge aucune table. **Les deux tests passent que la base `testing`
existe ou non.**

Preuve que la chaîne PostgreSQL fonctionne réellement :

```bash
./vendor/bin/sail artisan migrate --database=pgsql
./vendor/bin/sail artisan db:show
./vendor/bin/sail psql -U sail -d laravel -c '\l'
```

Et pour vérifier que la base `testing` existe :

```bash
./vendor/bin/sail psql -U sail -d laravel -tAc \
  "SELECT 1 FROM pg_database WHERE datname='testing';"
```

`1` = elle existe. Vide = à créer :

```bash
./vendor/bin/sail psql -U sail -d laravel -c 'CREATE DATABASE testing;'
```

`phpunit.xml` la pointe désormais (voir §13). Le premier test qui utilisera
`RefreshDatabase` prouvera que tout est branché — pas avant.

---

## 15. `Sail is not running.` — que faire

C'est le message que `sail artisan …` renvoie quand les **conteneurs sont
arrêtés** (veille de la machine, redémarrage, `sail down`). Sail ne dit jamais
lequel manque ni pourquoi.

Une seule commande règle les cas courants et **prouve** le résultat :

```bash
bash scripts/verifier-base.sh
```

Elle enchaîne :

| Étape | Ce qu'elle fait |
|---|---|
| 1 | vérifie que le démon Docker répond |
| 2 | démarre ce qui manque (`up -d`) et **attend `pg_isready`** jusqu'à 120 s |
| 3 | lit la version de l'extension `vector` |
| 4 | crée la base `testing` si elle manque (celle que `phpunit.xml` pointe) |
| 5 | affiche `migrate:status` |

Sortie 0 seulement si tout est vert. Sinon elle affiche la commande de réparation.

### Pourquoi c'était nécessaire

Les deux tests livrés par Laravel (`true === true` et un `GET /` sur
`welcome.blade.php`) **ne touchent aucune table**. Ils passent même quand
PostgreSQL est éteint. « `Tests: 2 passed` » ne prouve donc rien sur la base —
`verifier-base.sh` le prouve.
