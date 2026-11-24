#!/usr/bin/env python3
"""Vérifie que le service `pgsql` du fichier compose construit localement.

Sortie 0 si le service utilise bien build/context ./docker/pgsql,
1 sinon (ou si le service est introuvable).
"""
import os
import pathlib
import sys


def indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def block_of(lines: list[str], service: str) -> list[str]:
    """Retourne les lignes du service demandé (clé `service:` seule)."""
    out, inside, base = [], False, ""
    for line in lines:
        stripped = line.strip()
        if not inside:
            if stripped == f"{service}:" and not line.lstrip().startswith("#"):
                inside, base = True, indent_of(line)
            continue
        if stripped and not stripped.startswith("#") and len(indent_of(line)) <= len(base):
            break
        out.append(line)
    return out


def main() -> int:
    compose = os.environ.get("COMPOSE", "")
    path = pathlib.Path(compose)
    if not compose or not path.is_file():
        print(f"  ❌ fichier compose introuvable : {compose or '(non defini)'}")
        return 1

    block = block_of(path.read_text().splitlines(), "pgsql")
    if not block:
        print("  ❌ service 'pgsql' introuvable dans le compose")
        return 1

    text = "\n".join(block)
    if "build:" in text and "docker/pgsql" in text:
        print("  ✅ pgsql utilise build: ./docker/pgsql")
        return 0

    print("  ❌ pgsql n'utilise pas ./docker/pgsql (pas de pgvector)")
    for line in block[:8]:
        print(f"     {line.rstrip()}")
    print("     Remede : bash scripts/installer-sail.sh")
    return 1


if __name__ == "__main__":
    sys.exit(main())
