from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DIR = Path(__file__).parent
QUEUE_JSON = DIR / "candidats_a_valider.json"
QUEUE_CSV = DIR / "candidats_a_valider.csv"
REPORT_MD = DIR / "rapport-decouverte-candidats.md"

OFF_SCOPE_PATTERNS: list[tuple[str, str]] = [
    (r"concours|examens?_eep|examens?_service|examens?_collectivite|emplois_superieurs|experts\.xlsx|portail emploi public", "Hors périmètre : recrutement / concours de la fonction publique (MTNRA)."),
    (r"colonies de vacance|centres socio-sportifs|maisons de jeunes|centres d'accueil", "Hors périmètre : jeunesse / colonies / centres sportifs (MJCC)."),
    (r"etablissements.*(prive|public|scolaire|collegial|primaire|qualifiant|superieur|universitaire|cpge|bts)", "Hors périmètre : annuaire d'établissements scolaires/universitaires (MENPS/MESRSI)."),
    (r"tribunaux|cours d'appel|chambres d'appel|affaires (civiles|penales)|juridictions", "Hors périmètre : statistiques judiciaires (Ministère de la Justice)."),
    (r"hopitaux|soins de sante|centres de sante|offre de soins|protection de l'enfance|coaph|femmes", "Hors périmètre : santé opérationnelle / action sociale (MSPS/MSISF)."),
    (r"deputes|questions (orales|ecrites)|engagements des departements", "Hors périmètre : activité parlementaire (Parlement)."),
    (r"emissions-d-informations-2m|monitoring-genre|musees|agences de voyages|guides touristiques|code-postal|codes-postaux|agences-postales|phares|ports-du-royaume|corps-diplomatique|reseau-diplomatique", "Hors périmètre : médias, culture, annuaires ou cartographie administrative."),
    (r"watiqa|chikaya|actes-administratifs|demarches-administratives|egov|commissions-techniques-de-normalisation|catalogue-des-normes", "Hors périmètre : e-gouvernement, réclamations ou normalisation technique."),
    (r"accidents-de-la-circulation|permis-de-conduire", "Hors périmètre : sécurité routière (NARSA)."),
    (r"debit-moyen-journalier|pluie-journaliere|barrages", "Hors périmètre : hydrologie / météo brute."),
]

SUPERSEDED_PATTERNS: list[tuple[str, str]] = [
    (r"base 2007|base-2007", "Doublon historique : remplacé par la série HCP Base 2014."),
    (r"base 100\s*:?\s*2010|base-2010", "Doublon historique : remplacé par l'IPP Base 2018."),
    (r"1972-73|210 articles", "Doublon historique : remplacé par l'IPC Base 2017."),
    (r"mbp5", "Doublon historique : remplacé par la Balance des paiements MBP6."),
    (r"stat-hebdo-opcvm-201[6-9]|stat-hebdo-opcvm-202[0-5]", "Archive historique AMMC : remplacée par la série active 2026."),
    (r"2010-2020|2010-2019|2011\.xls|2010\.xls|2012\.xls|2013\.xls|2014\.xls", "Série historique figée (<= 2020) remplacée par des séries plus récentes."),
    (r"indice-cout-de-construction-des-agglomerations-de-la-region-tanger-tetouan-al-hoceima", "Doublon exact de titre MATNUHPV (conserver indice-du-cout-de-construction-...)."),
]


def evaluate_candidate(c: dict[str, Any]) -> tuple[str, bool, str]:
    title = str(c.get("titre") or "")
    url = str(c.get("url") or "")
    blob = f"{title} {url}".lower()
    fmt = str(c.get("format") or "").lower()
    p_score = int(c.get("score_pertinence") or 0)
    f_score = int(c.get("score_fiabilite") or 0)
    year = c.get("fraicheur_annee")

    if fmt not in (".xlsx", ".xls", ".xlsm", ".csv", ".json"):
        return ("REJETE", False, f"Format non tabulaire/API ({fmt}).")

    if f_score < 70:
        return ("REJETE", False, f"Fiabilité insuffisante ({f_score}/100).")

    for pat, reason in OFF_SCOPE_PATTERNS:
        if re.search(pat, blob):
            return ("REJETE", False, reason)

    for pat, reason in SUPERSEDED_PATTERNS:
        if re.search(pat, blob):
            return ("REJETE", False, reason)

    if year is not None and int(year) < 2021:
        return ("REJETE", False, f"Série ancienne ({year} < 2021) sans mise à jour récente.")

    if p_score < 50:
        return ("REJETE", False, f"Pertinence économique insuffisante ({p_score}/100).")

    return ("VALIDE", True, "")


def main() -> None:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = json.loads(QUEUE_JSON.read_text(encoding="utf-8"))
    candidates = data["candidats"]

    counts = Counter()
    reject_reasons = Counter()

    for c in candidates:
        status, allowed, reason = evaluate_candidate(c)
        c["statut_validation"] = status
        c["autorise_pour_collecte"] = allowed
        c["valide_par"] = "nyota-criteres-v1"
        c["date_validation"] = now_utc
        c["motif_rejet"] = reason
        counts[status] += 1
        if reason:
            reject_reasons[reason] += 1

    data["stats"]["valides"] = counts["VALIDE"]
    data["stats"]["rejetes"] = counts["REJETE"]
    data["stats"]["en_attente"] = 0

    QUEUE_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_cols = [
        "id_candidat", "statut_validation", "autorise_pour_collecte", "motif_rejet",
        "score_pertinence", "score_fiabilite", "domaine", "producteur", "format",
        "fraicheur_annee", "licence", "titre", "url", "raisons_pertinence", "raisons_fiabilite",
    ]
    with QUEUE_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols, delimiter=";")
        w.writeheader()
        for row in candidates:
            w.writerow({k: row[k] for k in csv_cols})

    valides = [c for c in candidates if c["statut_validation"] == "VALIDE"]
    md = [
        "# Résultat de la validation des sources candidates (Nyota)",
        "",
        "| Indicateur | Valeur |",
        "|---|---:|",
        f"| Total candidats évalués | **{len(candidates)}** |",
        f"| **Sources VALIDÉES (`autorise_pour_collecte = true`)** | **{counts['VALIDE']}** |",
        f"| **Sources REJETÉES (avec motif)** | **{counts['REJETE']}** |",
        "",
        "## Motifs de rejet appliqués",
        "",
        "| Motif de rejet | Nombre |",
        "|---|---:|",
    ]
    for r, n in reject_reasons.most_common():
        md.append(f"| {r} | {n} |")

    md.extend(
        [
            "",
            "## Aperçu des sources validées (Top 25 par score)",
            "",
            "| Pertinence | Fiabilité | Domaine | Producteur | Format | Année | Titre | URL |",
            "|---:|---:|---|---|---|---:|---|---|",
        ]
    )
    for row in valides[:25]:
        yr = row["fraicheur_annee"] if row["fraicheur_annee"] is not None else "n/a"
        title = row["titre"].replace("|", "\\|")[:75]
        md.append(
            f"| {row['score_pertinence']} | {row['score_fiabilite']} | {row['domaine']} | {row['producteur']} | {row['format']} | {yr} | {title} | [lien]({row['url']}) |"
        )

    REPORT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"Validation complete: VALIDE={counts['VALIDE']}, REJETE={counts['REJETE']}")


if __name__ == "__main__":
    main()
