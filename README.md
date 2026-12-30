# Cap-Mentor — collecte de données économiques du Maroc

Ce dépôt contient un pipeline Python de collecte traçable pour le registre du dossier **Données économiques Maroc**. Il télécharge les ressources ayant une URL de fichier explicite, vérifie les réponses et empreintes SHA-256, régénère un ensemble limité de dérivés déclarés, met à jour les statuts du registre, puis publie les archives courantes et les archives datées dans Google Drive.

## Résultat attendu

À chaque exécution, le pipeline produit trois ZIP courants et trois ZIP horodatés :

- `01_data_gov_maroc.zip`
- `02_csv_prets_maroc.zip`
- `03_institutions_international.zip`
- copies datées de la forme `01_data_gov_maroc_YYYYMMDDTHHMMSSZ.zip` (idem pour 02 et 03)

Les livrables de suivi incluent le classeur XLSX actualisé, les instantanés CSV du registre, un guide d’exécution, un manifeste SHA-256, un rapport JSON et un relevé des sources bloquées/non automatisées. Les archives courantes sont remplacées; les ZIP horodatés sont conservés.

## Planification et authentification

Le runner externe n’a pas encore été choisi ni authentifié : **aucun horaire hebdomadaire n’est configuré ou actif**. Le pipeline expose une commande CLI (`maroc-pipeline` ou `python -m maroc_data_pipeline`) afin de la raccorder au runner retenu sans dépendance à un fournisseur de planification précis.

Après choix du runner :

1. Choisir une identité Google de service. Selon le runner, utiliser une identité de workload/ADC ou une clé de compte de service stockée dans son gestionnaire de secrets; ne jamais ajouter de clé au dépôt ni la transmettre dans le chat.
2. Partager le dossier Drive **Ticket Backlog #1 – Données et registre** et le Google Sheet du registre avec cette identité, en rôle **Éditeur**.
3. Configurer l’identité dans l’environnement du processus. Le pipeline accepte `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_APPLICATION_CREDENTIALS` et les Application Default Credentials (ADC, dont identité attachée/WIF). Les variables facultatives `GOOGLE_SHEETS_ID` et `GOOGLE_DRIVE_FOLDER_ID` remplacent les valeurs par défaut de `src/maroc_data_pipeline/constants.py`.
4. Exécuter `maroc-pipeline --check-google`. Ce contrôle sans écriture valide l’authentification, le droit de créer dans le dossier, l’édition du Sheet et le remplacement des trois ZIP courants.
5. Lancer une validation `--dry-run`, examiner les rapports puis, après approbation, configurer `maroc-pipeline --publish` à la cadence retenue.

Le compte doit pouvoir lire les trois archives courantes, créer/remplacer les ZIP et livrables dans le dossier Drive, et mettre à jour les cellules de suivi du Sheet. Les identifiants Google ne sont jamais écrits dans Git ou dans les journaux. L’accès Drive utilisé dans cette conversation ne fournit pas automatiquement de credentials au runner.

## Exécution locale

Installation :

```bash
python -m pip install .
```

Exécution hors ligne sur les archives courantes (aucune requête HTTP) :

```bash
python -m maroc_data_pipeline \
  --registry-xlsx ./registre.xlsx \
  --baseline-dir ./archives-courantes \
  --offline \
  --output-dir ./run_output/local
```

Exécution locale avec collecte HTTP mais sans publication :

```bash
python -m maroc_data_pipeline \
  --registry-xlsx ./registre.xlsx \
  --baseline-dir ./archives-courantes \
  --output-dir ./run_output/local
```

Pour lire le registre et les archives courantes directement dans Drive, configurer `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_APPLICATION_CREDENTIALS` ou les ADC du runner. Avant une publication, lancer `maroc-pipeline --check-google` pour vérifier les droits sans modifier Drive ou Sheets. La publication réelle nécessite `--publish`; `--dry-run` prévaut et interdit toute écriture.

## Portée, provenance et limites

- Le classeur de référence contient **81 entrées sources**, **122 jeux data.gov.ma sélectionnés** et **250 lignes de ressources**. La sélection et la collecte restent **non exhaustives**; l’onglet `Ressources` est le plan opérationnel de téléchargement, pas une promesse que chaque URL principale du registre soit un fichier.
- Les ressources `Téléchargement direct` et les réponses API JSON inscrites comme sources natives sont récupérées. Les fichiers natifs sont conservés dans leur format original.
- Des conversions explicitement codées régénèrent les séries HCP ciblées depuis les classeurs officiels, filtrent les ZIP FAOSTAT sur le Maroc, transforment les réponses WDI et UN Comtrade en CSV. Les valeurs manquantes sont exclues selon les formats existants; les valeurs et métadonnées sources ne sont pas inventées.
- Les CSV natifs, dérivés et transcriptions restent distingués. Les transcriptions BAM et carburants ne sont pas actualisées automatiquement; elles gardent un statut explicite et, si disponible, la version antérieure est conservée. Tout HTTP 403, fichier invalide ou dérivé en échec est rapporté; aucune réponse d’erreur n’est traitée comme une donnée.
- Les sources domestiques officielles, les séries internationales et les proxies mondiaux restent différenciés. Les indices mondiaux, séries d’importation et variations de prix ne sont pas présentés comme des prix domestiques marocains.
- Le pipeline met à jour uniquement les champs opérationnels de l’onglet `Ressources` (taille, SHA-256, statut, précision) et les cellules de suivi de `CSV & formats` (lignes, octets, précision). Il conserve les autres champs du registre.
- Le service à la source peut bloquer un téléchargement ou modifier son format; les validations échouent explicitement plutôt que de publier un fichier HTML/erreur à la place d’un XLSX, ZIP, PDF ou JSON.

## Vérifications

Les tests utilisent des fichiers et réponses HTTP synthétiques; ils n’appellent pas les sites sources et ne nécessitent pas de credentials Google :

```bash
python -m unittest discover -s tests -v
```

Le compte rendu du run local complet, des contrôles d’intégrité et des limites du test réseau est dans [le rapport de validation](docs/validation-pipeline-2026-12-16.md).
