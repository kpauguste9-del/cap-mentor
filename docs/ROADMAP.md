# Roadmap technique — Cap Mentor

> Séquencement pensé pour que chaque jalon soit **démontrable** et pour que les
> fondations (identité, données, IA tracée) précèdent les fonctionnalités
> spectaculaires (voix, meet, génération). Inverser cet ordre produit une démo
> impressionnante impossible à mettre en production.
> Chaque jalon se termine par une revue technique : evals, budgets, PII.

---

## M0 — Fondations & garde-fous (2–3 semaines)

**Objectif : Codex produit du code conforme dès le premier jour.**

- [ ] `laravel/boost` installé, `AGENTS.md` fusionné, `/mcp` vérifié.
- [ ] Squelette `app/Modules/*` + conventions d'Action/DTO/Policy en place.
- [ ] Auth (Breeze/Fortify), rôles, policies, tests 401/403.
- [ ] Tokens de design extraits de la maquette (`resources/css/tokens.css`).
- [ ] i18n FR/EN/AR + squelette RTL.
- [ ] `AiCore` : interfaces `LlmClient`, `SttClient`, `TtsClient`, traces,
      budgets, kill switch, 1 agent trivial (« Sabi » version lecture seule).
- [ ] CI : Pint, PHPStan 6, **Pest 4** (`bash scripts/installer-pest.sh` —
      Laravel 13 ne le fournit plus), `composer audit`, `promptfoo` (jeu vide au début).
- [ ] Skill `privacy-minors` écrite **avant** toute table élève.
- [ ] Registre PII initialisé.

**Démo M0** : un utilisateur se connecte, voit son tableau de bord fidèle à la
maquette, change de langue, et le pipeline CI bloque une PR qui casse une règle.

## M1 — Forum & communauté (3 semaines)

- [ ] `Community` : catégories, threads, posts, réactions, recherche full-text.
- [ ] Reverb : diffusion temps réel, présence en ligne.
- [ ] File de modération + `ModeratorAgent` + seuils (skill `forum-moderation`).
- [ ] Réputation & badges (job nocturne).
- [ ] Playwright : poster, répondre, recevoir une notification live.

**Démo M1** : deux profs échangent en direct, un post douteux part en relecture.

## M2 — Meet vidéo (3–4 semaines)

- [ ] `Meet` : rooms logiques, créneaux, tokens LiveKit serveur, webhooks.
- [ ] Île JS salle d'appel : grille, mute, partage d'écran, reconnexion.
- [ ] Présence croisée Reverb ↔ LiveKit (un seul état affiché).
- [ ] Enregistrement audio (egress) + consentement + URL signée.
- [ ] `meeting_summaries` validés par un participant → publiables en thread.
- [ ] Tests réseau dégradé obligatoires (3G simulée).

**Démo M2** : un meet mentor ↔ nouveau prof, avec compte rendu publié au forum.

## M3 — Agent vocal Mentor (3–4 semaines)

- [ ] `MentorVoice` : scénarios, sessions, difficulté, état.
- [ ] Pipeline LiveKit Agents (VAD/STT/LLM/TTS), barge-in, transcription live.
- [ ] Bilan structuré + progression.
- [ ] Budgets : < 900 ms p50, < 0,15 €/session ; alertes.
- [ ] Évals `mentor.yaml` (40 scénarios) en CI.
- [ ] Skill `voice-agent` et `realtime-observability` à jour.

**Démo M3** : un entretien complet en français, puis en anglais, avec bilan.

## M4 — Bibliothèque & banque d'épreuves (4–5 semaines)

- [ ] `Library` : ressources, tags, filtres niveau/matière/format, favoris.
- [ ] `ExamBank` étage A : upload → OCR → segmentation → taxonomie → items
      `pending` (skill `exam-bank-rag`).
- [ ] Étage B : `pgvector` + full-text + retrieval hybride **filtré**.
- [ ] Écran de validation enseignant (le point de contrôle produit).
- [ ] Évals `exambank_retrieval` (recall ≥ 0,85, 0 % hors niveau).
- [ ] Serveur MCP `cap-mentor` : `search_exam_bank`, `get_item_provenance`.

**Démo M4** : dépôt d'un PDF d'examen → 12 items taggés → validation → apparaît
dans la bibliothèque filtrable.

## M5 — Séries adaptatives & espace élève (4 semaines)

- [ ] `Adaptive` : mastery, diagnostic, séquencement (skill `adaptive-mastery`).
- [ ] Génération de séries ancrée sur items validés, provenance obligatoire.
- [ ] Boucle attempts → mastery → nouvelle série.
- [ ] Espace élève + vue parent, PII pseudonymisée vers les LLM.
- [ ] Évals `exambank_generation` (100 % provenance, ≥ 98 % exactitude math).
- [ ] Skill `privacy-minors` auditée par un tiers.

**Démo M5** : un élève passe un diagnostic, reçoit une série expliquée, progresse.

## M6 — Industrialisation (continu)

- [ ] Billing & entitlements + quotas IA.
- [ ] Observabilité complète (Pulse, Sentry, dashboards latence/coût).
- [ ] Tests de charge : forum, meet (8 participants), ingestion en lot.
- [ ] Politique de rétention & purge automatisée testée.
- [ ] Runbooks d'incident : LLM indisponible, LiveKit indisponible, Reverb down.
- [ ] Revue de sécurité externe avant ouverture publique.

---

## Ce qui doit exister **avant** la première mise en production

1. Kill switch fonctionnel sur chaque agent.
2. Budgets de coût câblés et testés (une session ne peut pas dépasser son plafond).
3. Purge PII planifiée et vérifiée.
4. Évals en CI bloquantes.
5. Runbooks d'incident écrits.
6. Un enseignant réel a relu 20 sorties de chaque agent.

Tant que ces six points ne sont pas vrais, l'IA reste en démonstration interne.
