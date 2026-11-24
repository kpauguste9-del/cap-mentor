# Règles — ne jamais donner un code faux

> **Origine de ce fichier.** Chaque règle ci-dessous vient d'un échec réel de
> cette session, pas d'un principe général. La colonne « ce qui est arrivé »
> n'est pas une illustration : c'est la preuve que la règle a un coût.
>
> À lire avant d'écrire une commande, un script ou une config pour quelqu'un.

---

## Les 14 règles

### R1 — Ne jamais coder en dur un nom de fichier qu'un outil amont choisit

**Ce qui est arrivé.** `installer-sail.sh` cherchait `docker-compose.yml`. Sail
1.71+ écrit `compose.yaml`. Résultat : `FileNotFoundError` alors que Sail venait
d'annoncer « installed successfully ». **Les deux étaient vrais.**

**Règle.** Avant de référencer un fichier produit par un outil, lire la source
de l'outil. Si l'outil a une liste de candidats, utiliser la même liste, dans le
même ordre.

---

### R2 — Lire les contraintes amont avant de proposer une commande

**Ce qui est arrivé.** `composer require pestphp/pest` a échoué deux fois. Cause
réelle : `laravel/pao` exige Pest ≥ 4.6.3, Pest 4 refuse phpunit > 12.5.33, et
le projet avait 12.5.45. **Aucune version de Pest 4 n'était installable.**
Il fallait passer à Pest 5, et changer la contrainte racine `phpunit`.

**Règle.** Avant de proposer `require`, `install`, `upgrade` : ouvrir les
`composer.json` / `package.json` / `requirements` des paquets concernés et
vérifier que les contraintes peuvent coexister. Une commande qui ne peut pas
marcher ne doit jamais être donnée.

---

### R3 — Tester le script avant de le donner, sur un faux environnement

**Ce qui est arrivé.** Un vérificateur extrayait le bloc `pgsql` en `awk` et ne
sortait qu'une ligne : il aurait dit ❌ sur une installation correcte. Un autre
affichait « ✅ Sail opérationnel » alors qu'aucun conteneur ne tournait.

**Règle.** Tout script livré est exécuté d'abord dans un répertoire factice, avec
un faux `docker` sur le `PATH` qui journalise ses arguments et son entrée
standard. On couvre **au moins trois cas** : nominal, prérequis absent, état
déjà correct (relance). On colle la sortie réelle, pas la sortie espérée.

---

### R4 — Ne jamais écrire de configuration pour une machine qu'on n'a pas inspectée

**Ce qui est arrivé.** Le brief Mission 01 demandait `composer create-project`
dans un dépôt déjà rempli : l'exécuter aurait écrasé le squelette installé la
veille. Un `.env.example` annonçait `sqlite` et `127.0.0.1` sur une machine qui
tourne en conteneurs.

**Règle.** Une config se dérive d'un état constaté (`php -v`, `composer show`,
`docker compose ps`, `git log`). Jamais d'un souvenir ni d'un modèle par défaut.

---

### R5 — Ne pas inventer une valeur de substitution quand une commande échoue

**Ce qui est arrivé.** Devant un conflit de dépendances, le réflexe naturel
était de retirer `laravel/pao`. Or `pao` est « agent-optimized output for PHP
testing tools » : c'est précisément ce qui rend les tests lisibles par Codex.
Le retirer aurait cassé la cible du projet pour faire passer une commande.

**Règle.** Quand une contrainte bloque, identifier *quel* composant porte la
valeur métier avant d'en sacrifier un. Écrire la raison du choix dans le commit.

---

### R6 — Relire une source amont avant de l'affirmer

**Ce qui est arrivé.** J'ai annoncé « larastan n'a peut-être pas de version
Laravel 13 ». Faux : `v3.15.0` déclare `illuminate/support ^13`. J'ai aussi
annoncé « Pest 3 » dans trois documents, alors que Pest 3 exige phpunit ^11.5.56
et que Laravel 13 impose ^12.5.12.

**Règle.** Toute affirmation sur une version se vérifie dans le `composer.json`,
le `composer.lock` ou la source du paquet, et le résultat est cité. Pas de
« peut-être », pas de « probablement ».

---

### R7 — Un script doit être relançable sans rien détruire

**Ce qui est arrivé.** Un `trap EXIT` supprimait le dossier téléchargé quand le
script mourait à mi-parcours : tout était à reprendre. Un réparateur a supprimé
un squelette Laravel complet.

**Règle.** Trois états explicites et aucun destructif : déjà fait (sortie 0),
partiel (reprendre au bon endroit), vierge (tout faire). Jamais `rm -rf` sur un
artefact qu'on a produit.

---

### R8 — `docker run` toujours avec `-u "$(id -u):$(id -g)"`

**Ce qui est arrivé.** Les fichiers créés appartenaient à `root`. Git refusait
d'écrire son index. Le dépôt avait deux propriétaires.

**Règle.** Tout conteneur qui écrit dans un volume monté reçoit `-u` et
`-e COMPOSER_HOME=/tmp`. Le vérificateur contrôle la propriété des fichiers.

---

### R9 — Ne pas écrire de YAML avec une expression régulière multi-ligne

**Ce qui est arrivé.** Une regex a produit `context:` à 6 espaces au lieu de 12.
YAML invalide, message d'erreur illisible.

**Règle.** Traiter le YAML ligne par ligne, en copiant l'indentation de la ligne
remplacée, puis valider avec un parseur (`yaml.safe_load`) et comparer
l'arborescence avant/après.

---

### R10 — Vérifier un fichier généré par un outil, pas seulement son absence

**Ce qui est arrivé.** Deux fichiers `AGENTS.md` et `CLAUDE.md` livrés par
Laravel 13. Le premier écrasait un contrat de 333 lignes ; le second *demandait*
à l'agent de lancer `boost:install`, qui régénère le premier. Le second était
invisible tant qu'on ne lisait que les noms de fichiers.

**Règle.** Après une installation, lire le contenu de tout fichier de
configuration généré, en particulier ceux qui portent un nom qu'on utilise déjà.

---

### R11 — Ne pas conclure « vert » depuis un test qui ne touche pas la cible

**Ce qui est arrivé.** `Tests: 2 passed` alors que PostgreSQL était éteint. Les
deux tests livrés (`true === true`, `GET /` sur la page d'accueil) ne touchent
aucune table.

**Règle.** Un contrôle nomme ce qu'il prouve. Un test qui passe sans la
dépendance ne prouve rien sur elle ; il faut une requête réelle (`pg_extension`,
`pg_database`).

---

### R12 — Regarder le rendu, pas seulement le texte extrait

**Ce qui est arrivé.** Un PDF validé à l'extraction de texte contenait en réalité
`MOroot/MO`, et des colonnes d'une lettre de large. Techniquement valide,
illisible.

**Règle.** Pour tout livrable visuel, produire une image des pages et la
regarder. L'absence d'erreur n'est pas la preuve d'un résultat correct.

---

### R13 — Un échec de push n'autorise pas un contournement

**Ce qui est arrivé.** Un `git push` refusé, avec un diff qui « ajoutait » douze
fichiers déjà présents. Le réflexe tentant : `--force`. Le bon geste :
comprendre que l'espace de travail local avait divergé, `git fetch`, comparer,
puis réaligner.

**Règle.** Jamais de `push --force` ni de `reset --hard` sur un dépôt dont on
ne maîtrise pas l'état. Toujours `git status --short`, `git diff --cached
--stat` et `git log --oneline -3` avant et après.

---

### R14 — Corriger la cause, pas le symptôme

**Ce qui est arrivé.** Chaque `git pull` refusait sur `.gitignore`. La réponse
facile était de le dire à l'utilisateur. La vraie correction : le script
*fusionnait* le `.gitignore` de Laravel, qui contient `/.codex`, et masquait
ainsi la configuration Codex du projet.

**Règle.** Connaître le compte complet de ses corrections. Si la même panne
revient sous une autre forme, la cause n'a pas été trouvée.

---

## Tableau de correspondance incident → règle

| Incident réel | Règles |
|---|---|
| `FileNotFoundError: docker-compose.yml` | R1 |
| Conflit Pest / pao / phpunit | R2, R5, R6 |
| Vérificateur qui dit ✅ sans conteneur | R3, R11 |
| `composer create-project` dans un dépôt rempli | R4 |
| Larastan / Pest 3 annoncés à tort | R6 |
| `trap` qui efface le téléchargement | R7 |
| Fichiers à `root`, git bloqué | R8 |
| YAML invalide après regex | R9 |
| `AGENTS.md` et `CLAUDE.md` | R10 |
| `Tests: 2 passed` sans base | R11 |
| PDF illisible, validé au texte | R12 |
| Push refusé, HEAD orphelin | R13 |
| `git pull` refusé sur `.gitignore` | R14 |

---

## Les trois défauts de forme à corriger aussi

Ces règles portent sur le code. Trois défauts de communication ont coûté autant
de temps.

**Ne pas annoncer un succès avant la preuve.** « L'environnement est terminé »
s'est révélé faux deux fois. Formulation juste : « voici ce que le contrôle a
affiché ; s'il affiche ❌, voici quoi faire ».

**Ne pas répondre par des excuses.** Une excuse n'ajoute aucune information. La
remplacer par : ce qui a échoué, pourquoi, ce qui a été changé pour que ça ne
revienne pas, et le test qui le prouve.

**Ne pas empiler les commandes.** Une commande par bloc, avec le résultat
attendu écrit juste en dessous. Si l'utilisateur doit retenir cinq commandes, il
en oubliera trois.
