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

## 4. L'environnement est construit (2026-11-24)

| Composant | Version | Conteneur |
|---|---|---|
| Laravel | 13.43.0 | `cap-mentor-laravel.test-1` |
| PHP | 8.5.13 | |
| PostgreSQL | 17 + **pgvector 0.8.7** | `cap-mentor-pgsql-1` |
| Redis | 7 | `cap-mentor-redis-1` |
| Pest / PHPUnit | 5.3.7 / 13.4.7 | |

**Ne jamais relancer `composer create-project` : le squelette est en place.**

Les deux contrôles, à lancer avant de coder quoi que ce soit :

```bash
bash scripts/verifier-apres-bootstrap.sh
bash scripts/verifier-sail.sh
```

## 5. La prochaine action

**Versionner le squelette, puis lancer la Mission 01 dans Codex.**

```bash
cd ~/cap-mentor
./vendor/bin/sail up -d
git add -A
git status --short | head -20        # relire AVANT de committer
git commit -m "chore: squelette Laravel 13.43.0 (Sail, PG17+pgvector, Pest 5)"
git push origin arena/79f4a454-cap-mentor
```

Puis, dans Codex :

```bash
codex
```

et coller le contenu de `docs/BRIEF-CODEX-01.md` à partir de la ligne
`# MISSION 01`.

La mission est 100 % texte : aucune clé API, aucun serveur MCP, aucun test
vocal. La voix viendra en mission 02.

## 6. Les règles, si tu délègues à une IA

| Fichier | À qui |
|---|---|
| `docs/REGLES-DEV.md` | les 14 règles, chacune née d'un échec réel de ce dépôt |
| `docs/PROMPTS-IA.md` | quatre prompts prêts à coller (contexte, avant push, après échec, version courte) |

**Si un agent doit lire un seul fichier avant de coder, c'est
`docs/REGLES-DEV.md`.**

## 7. Quand quelque chose casse

Une seule page : **`docs/REPARATIONS.md`** — les huit pannes déjà rencontrées,
chacune avec son symptôme exact, sa cause vérifiée, la commande qui répare et la
preuve que c'est réparé.

Le raccourci, sans lire :

```bash
bash scripts/verifier-base.sh               # conteneurs arrêtés, base, pgvector
bash scripts/verifier-apres-bootstrap.sh    # dépôt sain
bash scripts/verifier-sail.sh               # Sail configuré ET démarré
```

Et le réflexe qui évite 80 % des problèmes : **les conteneurs s'arrêtent quand la
machine se met en veille.** `Sail is not running.` ne veut pas dire que c'est
cassé.

## 8. Où est archivé le reste

`docs/archive/` contient ce qui n'est plus actif : les 12 anciennes skills, les
tests STT darija (protocole et résultat), l'audit des skills, et l'ancien zip.
**Rien de tout ça n'est à lire pour démarrer.** C'est gardé comme trace.
