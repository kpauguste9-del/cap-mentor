# Pack de skills Codex — Cap Mentor

> Skills pour le projet **Cap Mentor** (simulation conversationnelle pour
> enseignants). Elles s'installent **globalement**, dans `~/.agents/skills/`,
> et non dans le dépôt.
>
> Version : 2026-11-23

## Installation (2 minutes)

```bash
# 1. Activer les skills
codex --enable skills
# ou de façon permanente, dans ~/.codex/config.toml :
#   [features]
#   skills = true

# 2. Installer
mkdir -p ~/.agents/skills
cp -R codex-skills/*/ ~/.agents/skills/

# 3. Vérifier
#    redémarrer Codex, puis en session : /skills
```

Ou avec le script fourni :

```bash
bash codex-skills/install.sh
```

**Si une skill n'apparaît pas :**
- `codex features list` → `skills` doit être à `true` ;
- le fichier doit s'appeler exactement `SKILL.md`, **directement** dans le
  dossier de la skill ;
- le frontmatter doit contenir `name` et `description` ;
- **redémarrer Codex** : les skills sont lues au démarrage de session.

> `~/.codex/skills/` fonctionne encore mais est **déprécié**. Utiliser
> `~/.agents/skills/`.

## Les 5 skills

| Skill | Déclencheur | Rôle |
|---|---|---|
| `simulation-tiers` | paliers, nombre d'interlocuteurs, ordre conseillé | la difficulté est un contexte, pas un curseur |
| `turn-arbiter` | qui parle, interruption, adressage, silence | le composant différenciant |
| `pedagogical-rubric` | critères, bilan, liaison formation | la grille métier |
| `voice-stack` | STT/TTS, latence, langues, protocole de test | la décision vocale |
| `simulation-engine` | session, métriques, rejeu | le cycle de vie |

Descriptions entre 101 et 123 caractères : sous le plafond de troncature de la
liste de découverte (~2 % du contexte).

## Deux règles qui gouvernent le pack

**1. Le fondateur possède le contenu, Codex possède le mécanisme.**
Le nombre de paliers, la liste des interlocuteurs, les critères exacts viennent
de toi (dans les seeds). Codex construit la structure qui les accueille et
**n'invente jamais l'échelle**. Si une information manque, il pose la question.

**2. La voix suit l'ADR 0001.**
Pipeline en cascade (STT → LLM → TTS). Aucun speech-to-speech pour un palier à
plusieurs interlocuteurs : une session S2S ne porte qu'une seule voix.

## Ordre de priorité en cas de conflit

```
1. AGENTS.md du dépôt      (invariants projet)
2. docs/adr/*.md           (décisions structurantes)
3. ces skills              (procédures par domaine)
4. ton bon sens            (en dernier — et pose la question)
```

## Ce que ce pack ne contient pas, volontairement

- L'échelle exacte des paliers (elle t'appartient).
- La liste des critères pédagogiques (elle t'appartient).
- Les skills de l'espace élève (`adaptive-mastery`, `exam-bank-rag`) : hors
  périmètre actif.
