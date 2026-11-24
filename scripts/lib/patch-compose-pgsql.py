#!/usr/bin/env python3
"""Remplace l'image du service `pgsql` par un build local ./docker/pgsql.

Pourquoi un fichier dédié plutôt qu'une regex dans le shell : l'indentation
d'un YAML ne se devine pas, elle se copie de la ligne `image:` remplacée.
Une regex mal ancrée produit `context:` à 6 espaces au lieu de 12, et Sail
refuse alors de démarrer avec une erreur illisible.

Le nom du fichier compose est lu dans la variable d'environnement COMPOSE
(Sail >= 1.71 génère `compose.yaml`, plus `docker-compose.yml`).

Usage :
    COMPOSE=compose.yaml python3 scripts/lib/patch-compose-pgsql.py
"""
import os
import pathlib
import sys


def indent_of(line: str) -> str:
    """Indentation (espaces/tabulations) précédant le premier caractère."""
    return line[: len(line) - len(line.lstrip())]


def main() -> int:
    compose = os.environ.get("COMPOSE", "")
    if not compose:
        print("ERREUR : la variable COMPOSE n'est pas définie.", file=sys.stderr)
        return 2

    path = pathlib.Path(compose)
    if not path.is_file():
        print(f"ERREUR : {path} introuvable.", file=sys.stderr)
        return 2

    lines = path.read_text().splitlines(keepends=True)

    out: list[str] = []
    in_pgsql = False
    svc_indent = ""
    done = False

    for line in lines:
        stripped = line.strip()

        # --- hors du service pgsql -------------------------------------------
        if not in_pgsql:
            if stripped == "pgsql:" and not line.lstrip().startswith("#"):
                in_pgsql = True
                svc_indent = indent_of(line)
            out.append(line)
            continue

        # --- dans le service pgsql -------------------------------------------
        # Sortie du bloc : une clé de même niveau ou moins indentée apparaît.
        if (
            stripped
            and not stripped.startswith("#")
            and len(indent_of(line)) <= len(svc_indent)
        ):
            in_pgsql = False
            out.append(line)
            continue

        if not done and stripped.startswith("image:"):
            ind = indent_of(line)
            out.append(f"{ind}build:\n{ind}    context: ./docker/pgsql\n")
            done = True
            continue

        out.append(line)

    if not done:
        print("ATTENTION : service 'pgsql' ou sa ligne 'image:' introuvable.")
        print(f"Édite {path} à la main : remplace l'image de pgsql par")
        print("  build:")
        print("    context: ./docker/pgsql")
        return 1

    path.write_text("".join(out))
    print(f"OK {path} : pgsql construit depuis ./docker/pgsql")
    return 0


if __name__ == "__main__":
    sys.exit(main())
