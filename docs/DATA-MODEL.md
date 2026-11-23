# Modèle de données — Cap Mentor

> Esquisse de référence. Toute migration doit rester cohérente avec ce document.
> **Toute nouvelle colonne contenant de la PII doit être ajoutée au §7 Registre PII.**
> PostgreSQL 17 + `pgvector`. UTC en base, `Africa/Casablanca` à l'affichage.

---

## 1. Identity

```
users                id, name, email, password, locale(fr|en|ar), timezone,
                     role(teacher|validator|student|parent|admin), status,
                     phone_e164, last_seen_at, created_at
teacher_profiles     user_id, headline, disciplines[], region, city,
                     experience_years, verified_at, verification_status,
                     bio, avatar_path, reputation_score
student_profiles     user_id, pseudo_id(uk), level(1AC..2BAC), stream,
                     school_ref, guardian_user_id, birth_year
guardian_consents    user_id, student_id, scope(jsonb), granted_at, revoked_at, document_hash
consent_logs         id, user_id, purpose, granted, ip_hash, user_agent_hash, created_at
```

Contraintes : `pseudo_id` généré au serveur, jamais dérivé du nom. Un élève n'a
**jamais** d'email ni de nom stocké en clair sans consentement tracé.

## 2. Classroom

```
schools              id, name, region, city, type(public|prive|mission)
classes              id, teacher_id, school_id, level, stream, discipline,
                     name, academic_year, join_code
class_students       class_id, student_id, status, joined_at
```

## 3. Learning

```
paths                id, slug, title, audience, duration_min
modules              id, path_id, position, title, duration_min
lessons              id, module_id, position, title, type(article|audio|quiz), body_md
quiz_questions       id, lesson_id, prompt, options(jsonb), correct_key, explanation
enrollments          id, user_id, path_id, started_at, completed_at, progress_pct
lesson_progress      user_id, lesson_id, state(todo|in_progress|done), score, completed_at
```

## 4. MentorVoice

```
scenarios            id, slug, title, persona(simulated_parent|struggling_student|group),
                     difficulty(1..3), locale, context_md, success_criteria(jsonb)
mentor_sessions      id, user_id, scenario_id, state(intro|roleplay|debrief|done),
                     started_at, ended_at, duration_s, difficulty_touched,
                     provider, model, cost_eur, guard_flags(jsonb)
session_turns        id, session_id, turn_index, speaker(mentor|user), text,
                     audio_ms, first_token_ms, latency_ms, stt_confidence
session_debriefs     session_id, score_confidence, points_forts(jsonb),
                     axes_progres(jsonb), phrase_modele, prochaine_etape,
                     validated_by_user_at
```

Rétention : `session_turns.text` purgé après N jours (configurable), agrégats
conservés. Les sessions d'un mineur sont tronquées dès la persistance.

## 5. Library

```
resources            id, author_id, kind(fiche|methode|epreuve|guide), title,
                     level, discipline, chapter, locale, file_path, pages,
                     visibility(private|community|public), status(draft|review|published),
                     download_count, rating_avg, search_tsv(tsvector generated)
resource_tags        resource_id, tag
resource_favorites   user_id, resource_id
resource_shares      resource_id, shared_with_user_id | category_id, created_at
```

Index : GIN sur `search_tsv` ; btree composite `(level, discipline, chapter)`.

## 6. Community (forum)

```
categories           id, slug, name, discipline, level, region, kind(discussion|question|annonce)
threads              id, category_id, author_id, title, slug, body_md,
                     state(open|answered|locked|removed), pinned, views,
                     last_activity_at, search_tsv(tsvector generated)
posts                id, thread_id, author_id, body_md, reply_to_post_id,
                     state(visible|pending_review|removed), edited_at, search_tsv
reactions            post_id, user_id, kind(helpful|merci|bravo), created_at  -- PK composite
reports              id, target_type(post|thread|user), target_id, reporter_id,
                     reason, state(open|actioned|dismissed), handled_by, handled_at
moderation_scores    target_type, target_id, risk_score, category, rationale,
                     model, prompt_version, decided_by(human|auto), created_at
```

Index : `threads(category_id, last_activity_at desc)` pour la liste ;
GIN sur les `search_tsv` ; `posts(thread_id, created_at)`.

## 7. Meet

```
rooms                id, name, topic, kind(peer_meet|office_hour|study_group|webinar),
                     host_id, category_id, scheduled_at, duration_min,
                     started_at, ended_at, max_participants, recording_policy(none|audio|full),
                     livekit_room_name(uk), status(scheduled|live|ended|cancelled)
room_participants    room_id, user_id, role(host|mentor|guest), joined_at, left_at,
                     connection_quality(jsonb), consent_recording_at
recordings           id, room_id, egress_id, kind(audio|composite), storage_path,
                     size_bytes, duration_s, status(starting|active|complete|failed),
                     retention_until
meeting_summaries    id, room_id, decisions(jsonb), advice(jsonb), actions(jsonb),
                     transcript_ref, status(pending|approved), approved_by, approved_at
mentorship_pairs     mentor_id, mentee_id, focus, started_at, ended_at
```

`livekit_room_name` est **le seul identifiant** utilisé dans les tokens et les
webhooks : ne jamais exposer l'`id` interne dans le monde LiveKit.

## 8. ExamBank (banque d'épreuves)

```
source_documents     id, uploaded_by, original_name, sha256(uk), mime, pages,
                     region, exam_kind, session_year, status(uploaded|extracted|segmented|failed),
                     ocr_confidence, storage_path, license_note
exams                id, source_document_id, title, level, stream, discipline,
                     exam_kind, session_year, region, duration_min, total_points
items                id, exam_id, source_document_id, page_from, page_to, position,
                     statement_md, statement_latex, difficulty(1..5),
                     chapter, competencies[], validation_status(pending|approved|rejected),
                     validated_by, validated_at, derived_from_item_id, variant_of,
                     search_tsv(tsvector generated), embedding vector(1536)
item_questions       id, item_id, position, prompt_md, answer_type(open|numeric|choice),
                     choices(jsonb), answer_latex, solution_md, points
taxonomy_nodes       id, parent_id, kind(level|stream|discipline|chapter|competency),
                     code(uk), label_fr, label_ar, label_en
taxonomy_links       item_id, taxonomy_node_id
ingestion_jobs       id, source_document_id, stage, status, attempts, error_class,
                     metrics(jsonb), started_at, finished_at
```

Index : HNSW sur `items.embedding` ; GIN sur `items.search_tsv` ;
btree `(chapter, difficulty)` et `(validation_status)`.

**Invariant** : `items.derived_from_item_id` est obligatoire pour tout item
généré (`validation_status = pending` d'un variant). Un item généré sans source
est rejeté à l'insertion par un check applicatif **et** une contrainte.

## 9. Adaptive (maîtrise & séries)

```
mastery_snapshots    id, student_id, competency_code, mastery numeric(4,3),
                     confidence numeric(4,3), attempts, successes, last_seen_at,
                     updated_at   -- PK (student_id, competency_code)
attempts             id, student_id, item_id, series_id, started_at, submitted_at,
                     answer(jsonb), is_correct, duration_s, hint_used
exercise_series      id, student_id, created_by, objective, level, discipline,
                     status(draft|pending_validation|approved|assigned|archived),
                     validated_by, validated_at, rationale_md, cost_eur
series_items         series_id, item_id, position, target_competency
```

`mastery_snapshots` est recalculable à partir de `attempts` : c'est un cache
dénormalisé assumé, jamais la source de vérité.

## 10. AiCore

```
prompts              id, agent, ref(file), version, checksum, model, active_from
llm_traces           id, trace_id(uk), agent, prompt_ref, prompt_version, model,
                     provider, tokens_in, tokens_out, cost_eur, latency_ms,
                     first_token_ms, session_ref, user_pseudo, guard_flags(jsonb),
                     outcome, error_class, created_at
agent_budgets        agent, plan, max_turns, max_cost_eur_session, max_calls_day
agent_flags          agent, enabled, kill_switch, updated_by, updated_at
eval_runs            id, agent, dataset, commit_sha, pass_rate, metrics(jsonb),
                     created_at
```

Partitionner `llm_traces` par mois dès la mise en production (volume).

## 11. Billing

```
plans                id, code, name, price_eur, interval, features(jsonb)
subscriptions        id, user_id, plan_id, provider, provider_ref, state,
                     current_period_end, cancel_at
entitlements         user_id, feature, quota, used, period_start, period_end
payments             id, subscription_id, provider_ref, amount, currency, state,
                     idempotency_key(uk), created_at
```

---

## Registre PII (à tenir à jour, exigence CNDP loi 09-08)

| Table.colonne | Donnée | Finalité | Base légale | Rétention | Accès |
|---|---|---|---|---|---|
| `users.email` | email | compte, notifications | contrat | vie du compte + 30 j | auth, support |
| `users.phone_e164` | téléphone | 2FA, rappels | contrat | vie du compte | auth |
| `student_profiles.birth_year` | année de naissance | adaptation pédagogique | consentement parental | 2 ans après inactivité | enseignant de la classe |
| `student_profiles.pseudo_id` | identifiant pseudonyme | usage IA | intérêt légitime | vie du compte | agents IA |
| `session_turns.text` | parole d'enseignant | entraînement, bilan | contrat | 90 j (audio), agrégats conservés | utilisateur, support sur demande |
| `recordings.*` | audio/vidéo | compte rendu de meet | consentement explicite | 30 j (configurable) | participants, host |
| `moderation_scores.*` | analyse de contenu | sécurité | intérêt légitime | 12 mois | modération |
| `attempts.answer` | réponses d'élève | progression | consentement parental | 3 ans | enseignant, élève |

Règles : aucun export non pseudonymisé vers un fournisseur LLM ; purge
automatique planifiée (`php artisan model:prune`) avec test de non-régression ;
toute nouvelle PII = ligne dans ce tableau **dans la même PR**.

---

## 12. Conventions transverses

- Clés primaires : `bigint` auto-incrémenté en interne, `ulid` public exposé
  (`public_id`) pour toute entité atteignable par URL. Pas d'ID séquentiel dans
  une URL publique.
- Suppression : `softDeletes` sur le contenu utilisateur (forum, ressources) ;
  suppression réelle sur les PII sensibles (droit à l'effacement).
- Horodatage : `created_at`, `updated_at` partout ; `deleted_at` si soft delete.
- Tout index est justifié par une requête réelle (commentaire dans la migration).
- Migrations réversibles et testées en `down()`.
