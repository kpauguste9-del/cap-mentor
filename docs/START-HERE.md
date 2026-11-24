# Commencer ici — Cap Mentor / Codex

> Ce fichier dit **quoi lire, dans quel ordre**, et **quoi faire**. Le reste du
> dépôt est du détail.

---

## 1. Lire, dans cet ordre

| # | Fichier | Pourquoi | Durée |
|---|---|---|---|
| 1 | `AGENTS.md` | le contrat : produit, stack, interdits | 10 min |
| 2 | `docs/TIERS.md` | le contenu des paliers (source de vérité) | 8 min |
| 3 | `docs/adr/0003-professeur-parle-francais.md` | **la décision qui débloque tout** | 4 min |
| 4 | `docs/adr/0001-couche-vocale.md` | cascade, pas speech-to-speech | 6 min |
| 5 | `docs/adr/0002-fournisseurs-vocaux.md` | Azure : voix validées, coûts, abstractions | 6 min |
| 6 | `docs/BRIEF-CODEX-01.md` | la mission en cours, phases A à F | 15 min |

## 2. Les 5 skills, à installer sur la machine

Elles ne vivent **pas** dans le dépôt. Destination : `~/.agents/skills/`.

```bash
cd ~/cap-mentor
bash codex-skills/install.sh
codex --enable skills      # puis redémarrer Codex
```

Détail complet : `docs/GUIDE-INSTALLER-SKILLS.md`.
Démarrage de Codex sur le dépôt : `docs/GUIDE-DEMARRER-CODEX.md`.

| Skill | Ce qu'elle empêche |
|---|---|
| `simulation-tiers` | d'inventer l'échelle des paliers ou de la coder en dur |
| `turn-arbiter` | de laisser le LLM choisir qui parle |
| `pedagogical-rubric` | de produire une grille non mesurable |
| `voice-stack` | de rouvrir le débat cascade vs S2S |
| `simulation-engine` | de mettre du LLM dans une transaction |

## 3. Ce qui est décidé et ne se rediscute pas

| Décision | Pourquoi |
|---|---|
| **Le professeur est l'apprenant** | il n'y a pas d'élève dans la simulation |
| **Le professeur parle français** | STT darija impossible (2 tests réels, ~53 % de WER partout) |
| **Voix des personas : Azure `ar-MA`** | vraies voix marocaines, ~0,09 $/session |
| **Cascade, pas speech-to-speech** | une session S2S = une voix, or il en faut 4 |
| **Paliers en données** | ajouter un palier sans migration |
| **Aucun déblocage** | le professeur choisit sa difficulté |

## 4. La prochaine action

**Lancer la Mission 01 (Phase A) dans Codex.** Elle est 100 % texte et ne dépend
d'aucun test vocal, d'aucune clé API, d'aucun serveur MCP.

Le prompt à coller est à la fin de `docs/GUIDE-DEMARRER-CODEX.md` §« Le lancement
de Codex — le bon message ».

## 5. Où est archivé le reste

`docs/archive/` contient ce qui n'est plus actif : les 12 anciennes skills, les
tests STT darija (protocole et résultat), l'audit des skills, et l'ancien zip.
**Rien de tout ça n'est à lire pour démarrer.** C'est gardé comme trace.
