# Validation du pipeline — 16 décembre 2026

## Conclusion

Le 16 décembre, une exécution complète `--dry-run --offline` a réussi à partir d’un export du registre et des trois ZIP courants lus depuis Google Drive. Elle a traité les 20 dérivations sans échec et produit trois ZIP courants et trois datés; les six passent `testzip()` et concordent avec le manifeste SHA-256. Aucune écriture Google n’a été effectuée.

La collecte réelle des sources et la publication restent à valider. Les sondes réseau précédentes n’ont pas atteint les hôtes économiques, et le processus Python n’a pas d’ADC; `--check-google` s’arrête donc avant l’appel API. Les connecteurs Drive/Sheets d’Arena, eux, sont valides et ont confirmé les droits d’édition en lecture seule. Aucune publication ni planification n’a été activée.

## Résultats

| Vérification | Résultat |
|---|---|
| Tests automatisés | 30 réussis; tests d’ADC, d’identifiants inline, de CLI et de précontrôle de droits sans écriture inclus |
| Compilation Python et `git diff --check` | Réussis |
| Installation locale du paquet et aide CLI | Réussies |
| Exécution CLI complète | `--dry-run --offline --run-at 2026-12-16T15:00:00Z`; 81 entrées, 122 jeux data.gov.ma, 250 ressources, 39 CSV; 20 dérivations réussies, 0 échec; 227 téléchargements directs non tentés |
| Archives produites | 3 ZIP courants et 3 datés; six ZIP valides, six empreintes conformes au manifeste; chaque daté identique à son courant |
| Google Drive/Sheets en lecture seule via les connecteurs | Credentials valides; dossier `canAddChildren=true`, registre et trois ZIP `canEdit=true`; export du Sheet et téléchargements des baselines réussis |
| `maroc-pipeline --check-google` depuis Python | Échec avant tout appel Google API: aucune ADC/credential dans le processus (`exit_code=1`) |
| Essai HTTP positif du téléchargeur/collecteur | JSON public de test reçu en HTTP 200, validé et copié avec SHA-256 dans un répertoire temporaire; ce n’est pas une source économique |
| Collecte live des sources économiques | Non validée; les sondes antérieures ont échoué avant réponse HTTP dans cet environnement |
| Publication Drive/Sheets | Non tentée; aucune cellule ou archive de production modifiée |
| Runner et horaire hebdomadaire | Non configurés |

Les trois dérivations manuelles ou non automatisées restent explicitement signalées; le rapport de run continue de déclarer la collecte non exhaustive.

## Limites du test réseau

Une collecte vers une URL réelle de `data.gov.ma` a échoué avant toute réponse HTTP (fermeture TLS). Un essai borné a sondé une URL par hôte source représenté dans le registre : aucun des 11 hôtes n’a fourni de fichier. Pour limiter les requêtes, cet essai utilisait un classeur temporaire réduit à un représentant par hôte; ses compteurs de dérivation ne sont pas retenus — le run hors ligne avec le registre complet ci-dessus fait foi. Ces résultats décrivent l’accès réseau depuis cet environnement de test, pas la disponibilité générale des sites sources.

Les credentials des connecteurs Google ont été validés. Les métadonnées Drive ont confirmé le droit de créer dans le dossier, le droit de modifier le Sheet et les trois ZIP. Le registre et les ZIP ont été lus/exportés avec ces connecteurs, sans écriture. Le test Python `--check-google` a aussi été relancé, mais s’est arrêté avant l’appel API car aucune identité ADC n’est installée dans ce processus (`exit_code=1`). L’identité Arena et celle du processus Python sont séparées. La publication réelle reste donc à valider.

## Étape requise avant l’activation

Depuis un runner choisi et authentifié, avec accès réseau aux sources officielles, exécuter d’abord le pipeline en `--dry-run`, examiner les rapports et comparer les empreintes. N’activer `--publish` et une cadence hebdomadaire qu’après validation explicite de cette exécution et des secrets du runner.
