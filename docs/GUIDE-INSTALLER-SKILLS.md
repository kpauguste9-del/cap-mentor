# Installer les skills dans Codex — guide débutant

> Tu n'as rien à comprendre au fonctionnement interne. Il y a **deux choses** à
> faire : copier 5 dossiers dans un endroit précis, et activer l'option dans
> Codex. Durée : 5 minutes.

---

## Avant tout : ce qu'est une « skill »

Une skill n'est **pas un programme**. C'est **un dossier qui contient un fichier
texte** nommé `SKILL.md`. Rien d'autre. Tu pourrais la créer avec le Bloc-notes.

Codex lit le nom et la description de chaque skill au démarrage. Quand ta
demande correspond à cette description, il ouvre le fichier et suit les
instructions. C'est tout.

```
~/.agents/skills/
├── simulation-tiers/SKILL.md
├── turn-arbiter/SKILL.md
├── pedagogical-rubric/SKILL.md
├── voice-stack/SKILL.md
└── simulation-engine/SKILL.md
```

`~` veut dire « ton dossier personnel » :
- **macOS** : `/Users/tonnom`
- **Linux** : `/home/tonnom`
- **Windows** : `C:\Users\tonnom`

---

## Étape 1 — Ouvrir un terminal

| Système | Comment |
|---|---|
| **macOS** | Touche `Cmd + Espace`, tape `Terminal`, Entrée |
| **Windows** | Touche Windows, tape `PowerShell`, Entrée |
| **Linux** | `Ctrl + Alt + T` |

Une fenêtre noire (ou blanche) s'ouvre avec du texte et un curseur. C'est normal.
Tu vas y coller des commandes, une par une.

---

## Étape 2 — Aller dans le dossier du projet

Il faut d'abord trouver où est le dossier `cap-mentor` sur ta machine.

```bash
cd ~/chemin/vers/cap-mentor
```

Remplace `chemin/vers` par le vrai chemin. Si tu ne le connais pas : dans le
Finder (mac) ou l'Explorateur (Windows), fais glisser le dossier `cap-mentor`
dans la fenêtre du terminal — le chemin s'écrit tout seul.

**Vérifie que tu es au bon endroit :**

```bash
ls codex-skills
```

Tu dois voir une liste :

```
README.md   install.sh   pedagogical-rubric   simulation-engine
simulation-tiers   turn-arbiter   voice-stack
```

> Sur Windows, remplace `ls` par `dir`.

Si tu vois cette liste, tu es au bon endroit. Sinon, voir § Problèmes en bas.

---

## Étape 3 — Créer le dossier de destination

```bash
mkdir -p ~/.agents/skills
```

Rien ne s'affiche : c'est normal, la commande a réussi.

> **Windows** :
> ```powershell
> New-Item -ItemType Directory -Force -Path "$HOME\.agents\skills" | Out-Null
> ```

---

## Étape 4 — Copier les 5 skills

**macOS / Linux :**

```bash
cp -R codex-skills/simulation-tiers codex-skills/turn-arbiter codex-skills/pedagogical-rubric codex-skills/voice-stack codex-skills/simulation-engine ~/.agents/skills/
```

**Windows (PowerShell) :**

```powershell
Copy-Item -Recurse -Force codex-skills\simulation-tiers,codex-skills\turn-arbiter,codex-skills\pedagogical-rubric,codex-skills\voice-stack,codex-skills\simulation-engine "$HOME\.agents\skills\"
```

---

## Étape 5 — Vérifier que la copie a marché

```bash
ls ~/.agents/skills
```

Tu dois voir exactement :

```
pedagogical-rubric   simulation-engine   simulation-tiers   turn-arbiter   voice-stack
```

Contrôle plus fin — vérifie qu'il y a bien un fichier `SKILL.md` dans chaque
dossier :

```bash
ls ~/.agents/skills/*/SKILL.md
```

Tu dois voir 5 lignes, une par skill.

> **Windows** : `dir "$HOME\.agents\skills"` puis
> `dir "$HOME\.agents\skills\*\SKILL.md"`

---

## Étape 6 — Activer l'option « skills » dans Codex

Les skills sont une option de Codex. Il faut l'activer une fois.

**Méthode A — en ligne de commande :**

```bash
codex --enable skills
```

**Méthode B — durable (recommandée) :**

Ouvre le fichier de configuration de Codex :

```bash
codex config edit
```

> Si cette commande n'existe pas sur ta version, ouvre directement le fichier :
> - macOS/Linux : `~/.codex/config.toml`
> - Windows : `C:\Users\tonnom\.codex\config.toml`
>
> ```bash
> mkdir -p ~/.codex && open ~/.codex/config.toml     # macOS
> nano ~/.codex/config.toml                          # Linux
> notepad "$HOME\.codex\config.toml"                 # Windows
> ```

Ajoute ces deux lignes (ou ajoute `skills = true` sous une section `[features]`
qui existe déjà) :

```toml
[features]
skills = true
```

Enregistre et ferme.

---

## Étape 7 — Vérifier que Codex voit les skills

**Redémarre Codex** : les skills sont lues au démarrage, jamais à chaud.

```bash
codex
```

Puis, dans la session Codex, tape :

```
/skills
```

Tu dois voir les 5 skills listées :
`simulation-tiers`, `turn-arbiter`, `pedagogical-rubric`, `voice-stack`,
`simulation-engine`.

**Deuxième vérification, très simple.** Demande à Codex :

> Quelles skills as-tu disponibles ? Liste-les.

Il doit te répondre avec les 5.

---

## Étape 8 — Comment s'en servir

Tu n'as **rien à faire** dans le cas normal : si ta demande correspond à la
description d'une skill, Codex la charge seul.

**Pour en invoquer une explicitement**, tape `$` suivi de son nom :

```
$turn-arbiter implémente la machine à états avec les 11 cas de test
```

```
$simulation-tiers ajoute la structure des paliers, sans inventer l'échelle
```

**Pour les voir** : `/skills`.

---

## Problèmes fréquents

| Symptôme | Cause | Solution |
|---|---|---|
| `codex: command not found` | Codex n'est pas installé ou pas dans le PATH | `npm i -g @openai/codex@latest` puis rouvrir le terminal |
| `/skills` ne renvoie rien | Skill pas activée | `codex features list` → `skills` doit être à `true`. Sinon refaire l'étape 6. |
| Une skill manque dans `/skills` | Mauvais emplacement du fichier | Le fichier doit s'appeler **exactement** `SKILL.md` et être **directement** dans le dossier de la skill. Pas `SKILL.md.txt`, pas de sous-dossier. |
| Rien n'apparaît après la copie | Codex n'a pas été redémarré | Fermer complètement Codex, relancer |
| `cp: No such file or directory` | Tu n'es pas dans le dossier du projet | Refaire l'étape 2 et vérifier avec `ls codex-skills` |
| `ls: .agents: No such file` | Dossier pas créé | Refaire l'étape 3 |
| `codex --enable skills` → option inconnue | Version trop ancienne | `npm i -g @openai/codex@latest`, puis réessayer |

---

## Méthode sans terminal (si vraiment tu préfères la souris)

1. Ouvre ton dossier personnel :
   - **macOS** : Finder → `Cmd + Shift + G` → tape `~` → Entrée
   - **Windows** : Explorateur → barre d'adresse → tape `%USERPROFILE%` → Entrée
2. Affiche les dossiers cachés :
   - **macOS** : `Cmd + Shift + .`
   - **Windows** : onglet Affichage → coche « Éléments masqués »
3. S'il n'existe pas, crée un dossier `.agents`, puis dedans un dossier `skills`.
4. Copie-colle les 5 dossiers (`simulation-tiers`, `turn-arbiter`,
   `pedagogical-rubric`, `voice-stack`, `simulation-engine`) depuis
   `cap-mentor/codex-skills/` vers `.agents/skills/`.
5. Redémarre Codex, puis `/skills`.

---

## Ce que ces skills changent concrètement

Une fois installées, quand tu demandes à Codex d'implémenter un arbitre de tour
de parole, il ne te proposera pas « un prompt qui demande au modèle de jouer les
deux personnes ». Il appliquera `turn-arbiter` : machine à états, 11 cas de
test, raisons tracées, aucune décision laissée au LLM.

Sans les skills, Codex fera ce qu'il fait par défaut : du plausible. Avec, il
fait ce que ton produit exige.
