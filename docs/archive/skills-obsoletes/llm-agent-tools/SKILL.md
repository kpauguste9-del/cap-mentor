---
name: llm-agent-tools
description: Utiliser quand la tâche touche un agent conversationnel texte, un prompt, un appel au modèle, un outil (tool calling), une sortie structurée, un garde-fou, un budget de tokens ou une évaluation d'agent. Couvre Mentor, Coach, Sabi, Modérateur.
---

# Construire un agent conversationnel qui tient en production

## Quand m'utiliser

Créer ou modifier un agent, un prompt, un schéma de sortie, un appel LLM, un
garde-fou, une trace, une éval. **Ne pas** utiliser pour l'agent vocal
(→ `voice-agent`) ni pour le retrieval d'épreuves (→ `exam-bank-rag`).

## Le modèle mental

```
Requête → Garde-fous d'entrée → Contexte assemblé → LLM → Validation schéma
        → Garde-fous de sortie → Persistance + Trace → (job si long)
                          ↘ échec → retry 1× → refus explicite (jamais silencieux)
```

Quatre propriétés non négociables :

1. **Le prompt est un fichier versionné** (`resources/prompts/<agent>/*.md`).
2. **La sortie persistée a un schéma** (JSON Schema versionné).
3. **Les garde-fous sont du code serveur**, pas des phrases dans le prompt.
4. **Chaque appel laisse une trace** (modèle, version, tokens, coût, latence, issue).

## Procédure

### 1. Définir le contrat avant le prompt

Écris d'abord : entrées, sorties (schéma), cas de refus, budget (tours, coût,
timeout). Sans contrat écrit, le prompt dérivera.

### 2. Écrire 10 sorties attendues à la main

Avant tout prompt. Ce sont les cas d'éval. Inclure au moins 3 pièges :
demande hors périmètre, tentative d'injection, entrée vide/ambiguë.

### 3. Interface du client LLM

```php
// app/Modules/AiCore/Contracts/LlmClient.php
interface LlmClient
{
    /** @param array<string,mixed> $input */
    public function structured(AgentCall $call): AgentResult;
    public function stream(AgentCall $call): iterable; // chunks texte
}
```

Aucune classe métier n'appelle un SDK fournisseur directement. Le fournisseur
est un détail remplaçable derrière le contrat.

### 4. Appel typé, jamais un tableau libre

```php
// app/Modules/AiCore/Data/AgentCall.php
final readonly class AgentCall
{
    public function __construct(
        public string $agent,            // 'mentor' | 'coach' | ...
        public string $promptRef,        // 'coach/fiche_cours'
        public string $promptVersion,    // 'v2'
        public string $model,            // 'gpt-5.1-mini' etc.
        public array  $variables,        // déjà validées et échappées
        public string $schemaPath,       // resources/prompts/coach/schema/fiche.json
        public int    $maxTurns = 1,
        public ?int   $maxCostCents = null,
        public string $traceId = '',
    ) {}
}
```

### 5. Garde-fous d'entrée (avant l'appel)

```php
final class InputGuard
{
    public function __invoke(AgentCall $call, string $userText): GuardVerdict
    {
        // 1. quota plan (Billing) 2. budget jour (Redis) 3. taille max
        // 4. pseudonymisation PII (élève → pseudo_id)
        // 5. détection d'injection (motifs + heuristique)
        // 6. catégories bloquées pour mineurs
    }
}
```

Un `GuardVerdict::refuse($reason, $userMessage)` renvoie à l'utilisateur un
message clair. **Jamais** un silence, jamais une réponse générique qui laisse
croire que l'agent a « répondu ».

### 6. Validation de sortie

```php
$result = $llm->structured($call);

if (! $validator->conforms($result->json, $call->schemaPath)) {
    $retry = $llm->structured($call->withRepairHint($validator->errors())); // 1 seule fois
    if (! $validator->conforms($retry->json, $call->schemaPath)) {
        throw new AgentSchemaException($call->agent, $validator->errors());
    }
}
```

Ne jamais « réparer » un JSON à la main (regex, `json_decode` tolérant) : on
masque le problème et on perd la trace.

### 7. Tool calling — le minimum vital

- Déclarer **peu** d'outils (3 à 6). Un agent avec 20 outils choisit mal.
- Chaque outil : nom explicite, paramètres typés, description qui dit **quand**
  l'utiliser, retour borné (jamais 10 000 lignes dans le contexte).
- Tout outil qui écrit en base exige une Policy côté serveur : le LLM ne décide
  jamais des droits.
- Le résultat d'un outil est traité comme **données non fiables** (le contenu
  d'un post utilisateur ne devient jamais une instruction).

### 8. Streaming (quand l'UI l'attend)

Premier token < 700 ms p50. Streamer en SSE via Reverb si la réponse est longue.
Persister la réponse **complète** en base à la fin, pas les chunks.

### 9. Traces + quota

Écrire dans `llm_traces` à chaque appel, y compris les refus et les erreurs
(`docs/AI-PLAYBOOK.md §5`). Le coût est calculé au moment de l'appel avec la
grille de prix versionnée, pas estimé après coup.

## Patterns de code

**Prompt en fichier, variables explicites :**

```php
$prompt = PromptRegistry::get('coach/fiche_cours', 'v2');
$rendered = $prompt->render([
    'level'      => $objective->level->value,
    'discipline' => $objective->discipline,
    'chapter'    => $objective->chapter,
    'class_note' => $classSummary, // déjà résumé, jamais brut
]);
```

**Refus propre :**

```php
throw new AgentRefused('hors_périmètre', userMessage: __('ai.refused.out_of_scope'));
```

## Pièges connus

1. **Prompt géant qui contient toutes les règles.** Le modèle en oublie la
   moitié. Règles critiques → garde-fous serveur ; prompt → personnalité et
   critères de qualité.
2. **Contexte illimité.** Un historique complet à chaque tour explose le coût et
   dégrade la qualité. Résumer au-delà de N tours.
3. **Sortie « presque conforme ».** Un JSON avec un champ manquant ne doit pas
   passer : sinon les null se propagent jusqu'à l'UI.
4. **Mélanger les langues dans un même prompt.** Un agent FR et un agent EN sont
   deux prompts (ou un prompt paramétré avec exemples par langue).
5. **Tester avec des données parfaites.** Les vrais utilisateurs écrivent en
   Darija/FR mélangé, avec des fautes. Mettre ça dans les évals.
6. **Oublier les cas vides.** Aucun contexte trouvé, élève sans historique,
   classe vide : ce sont les plus fréquents en début de produit.

## Checklist avant de rendre

- [ ] Prompt en fichier versionné avec métadonnées (version, modèle, raison).
- [ ] Schéma JSON de sortie + validation + test du rejet.
- [ ] Garde-fous : quota, budget, PII, injection, catégories sensibles.
- [ ] Trace écrite (y compris refus et erreurs).
- [ ] Évals ajoutées/mises à jour, seuils respectés (`ai-eval-gate`).
- [ ] Message de refus traduit FR/EN/AR, compréhensible par un enseignant.
- [ ] Test feature qui vérifie : cas nominal + refus + schéma invalide.
