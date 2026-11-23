# Référence UI — écrans de la maquette Cap Mentor

> Source : maquette « Cap Mentor — L'académie des profs » (Drive, `Sans titre.pdf`,
> ~40 écrans desktop + déclinaisons élève). Ce document traduit la maquette en
> inventaire technique pour l'implémentation.
> **À vérifier avec le fichier Figma** quand il sera disponible (`figma` MCP) :
> ce document est une lecture de la maquette, pas la maquette elle-même.

---

## 1. Ton et direction visuelle

- **Éditorial, chaleureux, sobre.** Fond crème, encre profonde, terracotta en
  accent, vert sauge pour les états positifs.
- **Phrases-manifestes** en gros titre (« Un bon enseignant, ça se construit. »,
  « La confiance commence dès la première rencontre. ») surmontées d'une
  micro-eyebrow en capitales espacées (« VOTRE PROCHAINE VICTOIRE »,
  « LE RÉFLEXE RELATIONNEL »).
- **Cartes arrondies** avec ombre douce, bordures fines, badges pill.
- **Beaucoup d'air**, colonnes larges, texte court. Jamais de densité de
  dashboard analytics.
- **Pied de page** systématique : « Un peu chaque jour — 10 minutes pour faire la
  différence. » + « Besoin d'un conseil ? » + « Fait pour enseigner, au Maroc. »

**Conséquence technique** : ces répétitions sont des composants
(`<x-layout.site-footer>`, `<x-ui.eyebrow>`, `<x-ui.manifesto>`), pas du copier-
coller dans chaque vue.

---

## 2. Inventaire des écrans → composants

### Public / marketing

| Écran | Contenu clé | Composants |
|---|---|---|
| Accueil | hero « Un bon enseignant, ça se construit. », démo agent vocal, 3 leviers (se former / pratiquer / préparer), communauté, bibliothèque, CTA | `home.hero`, `voice.demo-card`, `home.pillar`, `community.teaser`, `library.teaser`, `layout.site-nav` |
| Méthode / Établissements / Résultats | pages éditoriales | `layout.prose-page` |
| Espace élève (vitrine) | « Un cap clair. Des progrès qui durent. », constellation scolaire, maîtrise par élève | `student.hero`, `network.constellation`, `adaptive.mastery-meter` |

### Espace professeur

| Écran | Contenu clé | Composants |
|---|---|---|
| Vue d'ensemble | salutation, prochaine victoire, 4 KPI (fidélisation élèves, entraînements, confiance à l'oral, parcours), plan du jour (3 actions chronométrées), réflexe relationnel | `dashboard.greeting`, `dashboard.kpi-card`, `dashboard.today-plan`, `dashboard.insight-card` |
| Ma formation | progression 20 %, parcours 5 étapes (Trouver sa posture, Réussir la première rencontre, Redonner confiance, Faire vivre un groupe, Créer un lien qui dure) | `course.progress`, `course.step-list` |
| Leçon | module 02, leçon 1/3, « Accueillir l'inquiétude avant de parler de résultats », comparaison éviter/faire, réflexe en 3 temps, CTA lancer l'entretien | `lesson.layout`, `lesson.compare-pair`, `lesson.reflex-steps` |
| Agent vocal | sélecteur de scénario (Parent inquiet / Élève en difficulté / Gestion de groupe), contexte réseau, difficulté 2/3, transcription live, micro actif, pause, terminer, minuteur 02:34/08:00, sélecteur FR/EN, « Mes entretiens » | `room.voice-stage`, `voice.transcript`, `voice.controls`, `voice.scenario-picker`, `voice.lang-toggle` |
| Bibliothèque | recherche, filtres (Mathématiques, 3e année collège, Tous les formats, Programme marocain), onglets (Fiches, Méthodes, Anciennes épreuves, Mes favoris), 24 résultats, cartes typées (FICHE DE COURS, GUIDE, MÉTHODE PÉDAGOGIQUE, ANCIENNE ÉPREUVE), « + Partager une ressource », encart « La communauté enrichit votre banque d'épreuves » avec statuts Collecté ✓ / Extrait ✓ / Validation en attente | `library.filter-bar`, `library.resource-card`, `library.tabs`, `library.share-cta`, `exambank.pipeline-status` |
| Mes classes | classe 3e collège A, collège, chapitre, avancements 45→70 %, propositions à valider (Socle commun / Renforcement / Approfondissement), « Préparer avec mon coach » | `class.header`, `class.student-row`, `adaptive.series-proposal`, `class.review-bar` |
| Communauté | forum + meet : « Vos collègues sont aussi vos meilleurs alliés. », « Apprendre avec ses pairs », un mentor pour prendre du recul, ateliers vidéo | `community.hero`, `community.thread-list`, `meet.upcoming-card`, `mentor.match-card` |
| Cas du terrain | cas fictif, comment Mentor s'adapte (promesse vague → parent insistant / écoute → précision / prochaine étape → coopération), CTA lancer l'entretien | `case.brief`, `case.adaptation-table`, `voice.launch-cta` |
| Mon espace personnel | documents perso (ma fiche, bilan de séance, retour parent) avec statuts Brouillon / Prêt à relire | `workspace.doc-list`, `ui.status-badge` |

### Élève / parent (vitrine + espace)

| Écran | Contenu clé | Composants |
|---|---|---|
| Constellation scolaire | 1 professeur — 3 établissements — 6 élèves, vue réseau | `network.constellation` |
| Suivi personnalisé | Mathématiques 3e collège A, 3 élèves (Consolider / Approfondir / S'exercer) avec % par chapitre | `adaptive.student-progress` |
| Compétences connectées | calcul littéral → problèmes → équations, « voir ce qui débloque la suite » | `adaptive.competency-graph` |
| Prochain objectif | « Résoudre une équation en autonomie » + bouton visualiser les étapes | `adaptive.objective-card` |
| Ressources au bon moment | fiche + exercices corrigés, sujet + corrigé détaillé | `library.resource-compact` |

---

## 3. Détails d'interaction à ne pas rater

1. **Le plan du jour** (dashboard) est chronométré : `8 min`, `5 min`, `2 min`
   avec un ordre et une flèche. Ce n'est pas une liste de liens, c'est une
   séquence — l'ordre doit être calculé (job) et stable dans la journée.
2. **La difficulté 1⁄3** de l'agent vocal est visible et modifiable avant de
   lancer. Elle change la persona, pas le scénario.
3. **Le minuteur et la durée** (`02:34 / 08:00`) sont affichés : la session a une
   fin prévue, ce qui rassure. Ne pas masquer l'échéance.
4. **La transcription affiche les locuteurs et les horodatages** (`Mentor 00:29`,
   `Vous 01:05`) et un état « En cours de transcription… ».
5. **Le sélecteur FR/EN** est présent à côté de la transcription : changer de
   langue doit être possible avant et pendant la session.
6. **Les statuts de la banque d'épreuves** (Diagnostic → Collecté ✓ → Extrait ✓ →
   Validation en attente) sont un *pipeline visible*. C'est un différenciateur
   produit : l'enseignant voit où en est sa contribution.
7. **Les badges de rôle** (`Socle commun`, `Renforcement`, `Approfondissement`)
   sont des décisions de l'agent *proposées* puis validées — l'UI doit montrer
   clairement « Propositions à valider ».
8. **« Le professeur garde la main sur le contenu envoyé à chaque élève »** est
   une promesse affichée en clair dans la maquette : elle doit être vraie dans le
   code (statut `pending_validation`).

---

## 4. États manquants dans la maquette (à concevoir)

La maquette montre les états « pleins ». À produire avant l'implémentation :

- **Vide** : aucun thread, aucune ressource, aucun entretien, aucune classe.
- **Chargement** : squelettes de cartes, pas de spinner plein écran.
- **Erreur** : API indisponible, upload rejeté, token de room expiré.
- **Temps réel** : `connecting`, `reconnecting`, `paused`, `muted`, `ended`.
- **Permission** : micro refusé, caméra refusée, consentement d'enregistrement
  refusé par un participant.
- **Mobile 360 px** : la grille d'appel doit rester utilisable au téléphone.
- **RTL arabe** : tous les écrans, avec des libellés plus longs.

---

## 5. Traduction maquette → tokens

Les valeurs ci-dessous sont une **extraction approximative** de la maquette PDF.
À confirmer avec le Figma avant de figer `tokens.css`.

| Rôle | Valeur indicative | Usage |
|---|---|---|
| Fond crème | `#FAF6EF` | fond de page |
| Encre | `#1F1B16` | titres, texte principal |
| Encre douce | `#5B5348` | texte secondaire |
| Terracotta | `#B4552D` | accents, liens, CTA (variante assombrie pour le texte petit) |
| Sauge | `#6B7F63` | succès, badges positifs |
| Bordure | `#E7DFD2` | séparateurs, cartes |
| Rayon carte | `20px` | cartes, panneaux |
| Rayon pill | `999px` | badges, boutons arrondis |
| Titre | serif éditorial (type Fraunces) | manifestes, titres de section |
| Corps | sans-serif humaniste (type Inter) | texte courant |

Vérification obligatoire : contraste AA sur chaque paire texte/fond réellement
utilisée, en particulier terracotta sur crème en petit corps.
