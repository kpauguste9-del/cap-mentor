# Démarrer Codex sur Cap Mentor — guide débutant

> Deux erreurs t'ont bloqué : une erreur d'authentification GitHub, et un `cd`
> dans un dossier qui n'existait pas (parce que le clone avait échoué avant).
> Les deux sont normales quand on débute. Voici la marche à suivre.

---

## Pourquoi le clone a échoué

GitHub **n'accepte plus ton mot de passe** pour les opérations Git depuis 2021.
Ce que tu tapes dans le champ « Password » doit être un **jeton personnel** (un
mot de passe spécial), jamais ton mot de passe de compte.

Et comme le clone a échoué, le dossier `cap-mentor` n'a pas été créé — d'où le
second message « Aucun fichier ou dossier de ce nom ». **Les deux erreurs sont
liées : la seconde est la conséquence de la première.**

---

## Méthode la plus sûre : GitHub CLI

Elle évite complètement les jetons et les fenêtres de mot de passe.

### 1. Installer `gh`

| Système | Commande |
|---|---|
| **Ubuntu / Debian** | `sudo apt install gh` |
| **Fedora** | `sudo dnf install gh` |
| **macOS** | `brew install gh` |
| **Windows** | `winget install --id GitHub.cli` |

### 2. Se connecter (une seule fois)

```bash
gh auth login
```

Réponds aux questions ainsi :

```
? What account do you want to log into?        → GitHub.com
? What is your preferred protocol?             → HTTPS
? Authenticate Git with your GitHub creds?     → Yes
? How would you like to authenticate?          → Login with a web browser
```

Il affiche un **code à 8 caractères** (ex. `A1B2-C3D4`). Il ouvre ton navigateur
(ou te donne une adresse). Tu colles le code, tu autorises, c'est fini.

Vérification :

```bash
gh auth status
```

Tu dois lire `Logged in to github.com as kpauguste9-del`.

### 3. Cloner

```bash
cd ~
gh repo clone kpauguste9-del/cap-mentor
cd cap-mentor
```

`gh` gère l'authentification tout seul. Aucun mot de passe demandé.

⚠️ **Ton dépôt est privé** : la méthode `gh` est la meilleure option. Le lien de
téléchargement automatique de GitHub ne fonctionne pas sur un dépôt privé sans
authentification.

### 4. Se placer sur la bonne branche

La branche `main` est presque vide. Tout le travail est sur une autre branche :

```bash
git checkout arena/79f4a454-cap-mentor
```

Vérification — tu dois voir `AGENTS.md` et `codex-skills` :

```bash
ls
```

### 5. Lancer Codex

```bash
codex
```

---

## Méthode alternative : jeton personnel (PAT)

Si tu ne veux pas installer `gh`.

### 1. Créer le jeton

1. Va sur https://github.com/settings/tokens
2. **Generate new token** → **Generate new token (classic)**
3. Note : `cap-mentor-local`
4. Expiration : 90 jours
5. Coche la case **`repo`** (tout le groupe)
6. **Generate token**
7. **Copie le jeton tout de suite** (commence par `ghp_...`) — il ne sera plus
   jamais affiché.

### 2. Cloner avec le jeton dans l'URL

```bash
cd ~
git clone https://TOKEN@github.com/kpauguste9-del/cap-mentor.git
cd cap-mentor
git checkout arena/79f4a454-cap-mentor
```

**Remplace `TOKEN` par ton jeton**, sans les chevrons, sans espace.

### 3. Éviter de retaper le jeton à chaque fois

```bash
git config --global credential.helper store
```

Le premier `git push` demandera le jeton une fois, puis il sera mémorisé.

> ⚠️ Ne colle **jamais** ton jeton dans une conversation, un fichier du dépôt, ou
> un document Google. Si tu penses qu'il a fuité, révoque-le immédiatement sur la
> page des jetons.

---

## Si tu préfères ne pas utiliser Git du tout

Tu peux télécharger une archive et la décompresser :

1. Ouvre https://github.com/kpauguste9-del/cap-mentor dans ton navigateur (connecté).
2. Sélecteur de branche → choisis **`arena/79f4a454-cap-mentor`**.
3. Bouton vert **Code** → **Download ZIP**.
4. Décompresse dans ton dossier personnel. Tu obtiens un dossier
   `cap-mentor-arena-79f4a454-cap-mentor/`.
5. ```bash
   cd ~/cap-mentor-arena-79f4a454-cap-mentor
   codex
   ```

Limite : pour pousser tes modifications plus tard, il faudra quand même
l'authentification. Mais pour **lire le contrat et travailler maintenant**, ça
suffit.

---

## Le lancement de Codex — le bon message

Une fois dans le bon dossier, lance `codex` puis colle ceci :

---

Lis `AGENTS.md`, `docs/adr/0001-couche-vocale.md`, puis les skills
`simulation-tiers`, `turn-arbiter`, `pedagogical-rubric`, `voice-stack`,
`simulation-engine`.

Tu travailles dans le dépôt `cap-mentor`. Les skills sont installées
globalement (`~/.agents/skills/`) ; le contrat projet et les décisions sont
**ici**, dans `AGENTS.md` et `docs/adr/`.

**Décision non rediscutable :** pipeline vocal en cascade (ADR 0001). Aucune API
speech-to-speech pour un palier multi-personas — une session S2S ne porte qu'une
seule voix, or le produit exige plusieurs personas distinctes dans la même
conversation. N'ouvre pas la documentation Gemini Live, OpenAI Realtime ou
Moshi. Si tu penses que l'ADR est erronée, réponds en 10 lignes à cette seule
question : *où ce composant décide-t-il que c'est le second parent qui répond,
et non le premier ?* Sinon, applique l'ADR.

**Mission :** suis `docs/BRIEF-CODEX-01.md` à la lettre, en commençant par la
Phase A. Aucune voix dans cette mission — le moteur de simulation en texte.

**L'environnement est DÉJÀ construit** : Laravel 13.43.0, PHP 8.5.13,
PostgreSQL 17 + pgvector 0.8.7, Redis, Pest 5.3.7, dans trois conteneurs Sail.
**Ne lance jamais `composer create-project`**, ne réinstalle ni Sail ni Pest.
Toutes les commandes passent par Sail : `./vendor/bin/sail artisan …`,
`./vendor/bin/sail pest`, `./vendor/bin/sail composer …`. Si un conteneur est
arrêté, c'est `./vendor/bin/sail up -d`, et rien d'autre.

**Avant d'écrire du code, réponds par :** (a) ta lecture en 5 lignes, (b) le
plan de fichiers, (c) tes questions bloquantes.

---

## Vérifications rapides

| Ce que je tape | Ce que je dois voir |
|---|---|
| `gh auth status` | `Logged in to github.com as kpauguste9-del` |
| `cd ~/cap-mentor` | aucune erreur |
| `git branch --show-current` | `arena/79f4a454-cap-mentor` |
| `ls AGENTS.md` | `AGENTS.md` |
| `ls codex-skills` | la liste des skills |
| `codex` puis `/skills` | les 5 skills |

---

## Erreurs fréquentes

| Message | Cause | Solution |
|---|---|---|
| `Invalid username or token` | mot de passe au lieu d'un jeton | refaire §gh ou §PAT |
| `cd: cap-mentor: Aucun fichier ou dossier` | le clone a échoué avant | refaire le clone d'abord, **puis** le `cd` |
| `Repository not found` | dépôt privé + pas connecté | `gh auth login` |
| `Permission denied (publickey)` | SSH sélectionné sans clé | refaire `gh auth login` en choisissant **HTTPS** |
| `fatal: not a git repository` | tu n'es pas dans le dossier | `cd ~/cap-mentor` |
| `codex: command not found` | Codex pas installé | `npm i -g @openai/codex@latest` |
