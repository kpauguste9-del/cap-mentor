---
name: privacy-minors
description: Utiliser dès qu'une tâche touche des données d'élève ou de parent, un consentement, une rétention, une purge, un export, un appel à un fournisseur LLM contenant du contenu utilisateur, ou un enregistrement audio/vidéo.
---

# Données de mineurs : la règle avant la fonctionnalité

## Quand m'utiliser

Espace élève, parent, consentement, rétention, purge, export, prompt contenant du
contenu utilisateur, enregistrement de meet, session vocale d'un mineur.
**Avant d'écrire la première ligne**, pas après.

## La règle

Cap Mentor traite des données d'enfants dans un cadre légal marocain (loi 09-08
sur la protection des données personnelles, déclaration CNDP). La contrainte
n'est pas « ne pas utiliser l'IA », c'est **minimiser, pseudonymiser, tracer,
purger**.

Quatre principes :

1. **Minimisation** — ne pas collecter ce qui n'a pas de finalité écrite.
2. **Pseudonymisation** — les agents IA voient `stu_7f3a`, jamais un nom.
3. **Traçabilité** — finalité, base légale, durée, dans le registre PII.
4. **Purge** — automatique, planifiée, testée.

## Procédure

### 1. Avant d'ajouter une colonne

Trois questions obligatoires :

1. Quelle **finalité** ? (si tu ne peux pas l'écrire en une phrase, ne collecte pas)
2. Quelle **durée** de conservation ?
3. Qui y a **accès** (rôles) ?

Puis ajouter la ligne au **Registre PII** (`docs/DATA-MODEL.md §11`) **dans la
même PR**. Une colonne PII sans ligne au registre est une PR incomplète.

### 2. Identité élève

```php
// ✅
'pseudo_id' => 'stu_'.Str::lower(Str::random(8)),   // généré serveur
// ❌ jamais dérivé du nom, de l'email ou de la date de naissance
```

- L'élève n'a **pas** d'email obligatoire ; l'accès se fait par code de classe
  ou par le compte du parent.
- Nom réel : uniquement si le parent le fournit pour son propre usage, dans un
  champ séparé, jamais envoyé à un LLM.

### 3. Ce qui part vers un fournisseur LLM

| ✅ Autorisé | ❌ Interdit |
|---|---|
| `pseudo_id`, niveau, filière, compétences, historique agrégé | nom, prénom, email, téléphone |
| énoncé de l'exercice (public) | établissement, ville identifiante |
| réponse de l'élève, sans identité | photo, voix brute non consentie |
| extrait de transcript tronqué | transcript complet d'un mineur |

Un test automatique vérifie qu'aucun payload de prompt ne contient d'email ni de
nom d'élève (liste noire + regex + test sur les builders de contexte).

### 4. Consentement

```php
final class RecordConsentAction
{
    public function __invoke(User $guardian, Student $student, ConsentScope $scope): Consent
    {
        // version du texte, hash du document, IP hachée (pas en clair), user-agent haché
        // consent_logs : immuable, jamais modifié, jamais supprimé
    }
}
```

- Consentement **explicite et séparé** par finalité (données pédagogiques,
  enregistrement de meet, usage de l'IA).
- Retrait possible et effectif : les traitements dépendants s'arrêtent.
- Historique immuable : on doit pouvoir prouver *ce qui* a été accepté, *quand*,
  avec *quelle version du texte*.

### 5. Rétention et purge

```php
// app/Console/Commands/PurgeExpiredDataCommand.php
final class PurgeExpiredDataCommand extends Command
{
    protected $signature = 'cap:purge-expired {--dry-run}';

    public function handle(): int
    {
        // session_turns.text > 90 jours (enseignants) / tronqué immédiatement (mineurs)
        // recordings > retention_until
        // attempts > 3 ans
        // llm_traces > 12 mois (agrégats conservés)
        // consentements révoqués > traitement arrêté sous 30 jours
    }
}
```

- Planifié (`Schedule::command(...)->daily()`), avec `--dry-run` et un rapport.
- **Testé** : un test feature crée des lignes datées et vérifie la purge.
- Les agrégats (scores, compteurs) survivent ; le contenu identifiant disparaît.

### 6. Enregistrements de meet

- Consentement par participant, avant démarrage, tracé (`consent_recording_at`).
- Un refus **bloque** l'enregistrement (pas d'avertissement, pas de contournement
  par le host).
- Bandeau visible pendant toute la durée.
- `retention_until` dès la création ; purge vérifiée ; URL signée expirante.
- Stockage chiffré au repos si le fournisseur le permet ; sinon documenter la
  limite.

### 7. Accès et journalisation

- Policies strictes : un enseignant voit ses classes, pas celles du voisin.
- Journal d'accès aux données sensibles (`recordings`, transcripts) : qui a lu
  quoi, quand. Indispensable en cas de réclamation.
- Support : accès temporaire, tracé, justifié par un ticket.

### 8. Export et droit à l'effacement

- Export : un format lisible (JSON + PDF récapitulatif), sans données d'autres
  élèves.
- Effacement : suppression réelle des PII (pas seulement `softDeletes`), avec
  conservation des preuves légales strictement nécessaires (consentements).
- Documenter le délai d'exécution (ex. 30 jours) et le respecter.

## Pièges connus

1. **Ajouter une table élève sans ligne au registre PII.** Dette de conformité
   invisible, très coûteuse à régulariser.
2. **Mettre le nom dans le prompt « pour que ce soit plus naturel ».** Fuite
   directe vers un tiers.
3. **Logs applicatifs qui capturent le payload complet.** Le nom arrive dans les
   logs, puis chez Sentry. Filtrer à la source (`Log::shareContext` nettoyé,
   scrubber Sentry).
4. **Consentement regroupé** (« j'accepte tout »). Non valable pour des finalités
   distinctes, surtout pour un mineur.
5. **Rétention écrite mais jamais exécutée.** Une durée non purgée n'existe pas.
6. **Soft delete sur des PII.** La ligne reste en base : ce n'est pas un
   effacement.
7. **Enregistrement sans consentement tracé.** Risque juridique immédiat, sans
   recours.
8. **Copier des données de production en local.** Interdit, même « pour débugger ».

## Checklist avant de rendre

- [ ] Finalité, durée, accès écrits pour chaque nouvelle donnée.
- [ ] Ligne ajoutée au Registre PII dans la même PR.
- [ ] Aucune PII de mineur dans un prompt, un log, une trace LLM, une URL.
- [ ] Consentement explicite par finalité, versionné, retirable, journalisé.
- [ ] Purge planifiée + testée + rapport.
- [ ] Enregistrements : consentement bloquant, URL signée, `retention_until`.
- [ ] Policies + tests négatifs sur l'accès croisé entre classes.
- [ ] Journal d'accès aux données sensibles.
- [ ] Aucune donnée de production en local (seeds/factories uniquement).
