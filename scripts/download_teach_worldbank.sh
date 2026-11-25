#!/usr/bin/env bash
# Script de téléchargement des documents officiels Teach Primary (Banque Mondiale) en Français
# Licence officielle : Creative Commons Attribution 4.0 IGO (CC BY 4.0 IGO)

set -e

TARGET_DIR="$(dirname "$0")/../docs/worldbank-teach"
mkdir -p "$TARGET_DIR"

echo "Téléchargement des ressources officielles Teach Primary (Banque Mondiale) dans $TARGET_DIR ..."

# 1. Manuel de l'observateur complet + Fiche d'observation en Français (2e édition)
curl -L -o "$TARGET_DIR/TeachPrimary-Manuel-Observateur-FR.pdf" \
  "https://thedocs.worldbank.org/en/doc/ea05e9554e42d3291ef9068aadb05280-0200022022/related/TeachPrimary-Manuel-D-observateur.pdf"

# 2. Synthèse d'implémentation en Français
curl -L -o "$TARGET_DIR/TeachPrimary-Synthese-FR.pdf" \
  "https://thedocs.worldbank.org/en/doc/bd7b15d459fe78fab0201297b9f4a45d-0200022022/related/Teach-Implementation-Brief-french-04052022.pdf"

# 3. Guide de facilitation du coaching individuel 1-1 (Programme Coach - Banque Mondiale)
curl -L -o "$TARGET_DIR/WorldBank-Coach-1-on-1-Guidance-EN.pdf" \
  "https://thedocs.worldbank.org/en/doc/5b7f39c1822ef0127c8596fe0fb1ced0-0200022022/related/20220615-Facilitating-Effective-1-1-Coaching-Sessions-FINAL.pdf"

# 4. Catalogue des ressources complémentaires (liens vers SurveyCTO/XLSForm & templates Excel PAPI)
curl -L -o "$TARGET_DIR/TeachPrimary-Complementary-Resources.pdf" \
  "https://thedocs.worldbank.org/en/doc/bd7b15d459fe78fab0201297b9f4a45d-0200022022/related/Update-TeachPrimary-ComplementaryResources-06072022.pdf"

echo "Téléchargement terminé avec succès ! Fichiers enregistrés dans : $TARGET_DIR"
ls -lh "$TARGET_DIR"
