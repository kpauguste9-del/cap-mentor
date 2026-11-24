#!/usr/bin/env bash
# ============================================================================
# Environnement commun aux scripts qui appellent `docker compose`.
#
# À sourcer, pas à exécuter :
#   source scripts/lib/compose-env.sh
#
# `bin/sail` exporte APP_PORT, APP_SERVICE, APP_USER, DB_PORT, WWWUSER et
# WWWGROUP avant d'appeler docker compose (lignes 146-151 de bin/sail,
# v1.71.0). Sans ces variables, compose affiche des avertissements :
#
#   WARN[0000] The "WWWGROUP" variable is not set. Defaulting to a blank string.
#   WARN[0000] The "WWWUSER" variable is not set. Defaulting to a blank string.
#
# Ils sont inoffensifs mais ils polluent la sortie et donnent l'impression
# d'une panne. On les fournit donc ici avec les mêmes valeurs par défaut.
# ============================================================================

# Ne rien faire si on est exécuté au lieu d'être sourcé.
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  echo "Ce fichier doit être sourcé : source scripts/lib/compose-env.sh" >&2
  exit 2
fi

export APP_PORT="${APP_PORT:-80}"
export APP_SERVICE="${APP_SERVICE:-laravel.test}"
export APP_USER="${APP_USER:-sail}"
export DB_PORT="${DB_PORT:-5432}"
export WWWUSER="${WWWUSER:-$(id -u)}"
export WWWGROUP="${WWWGROUP:-$(id -g)}"
