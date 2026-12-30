from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import requests

# Reproducible discovery script for Nyota (Morocco: economy, prices, markets).
# Produces a human-validation queue; NEVER auto-validates or triggers collection.

OUT_DIR = Path(__file__).parent
USER_AGENT = "Nyota-Source-Discovery/1.0 (+human-validation-queue; no-auto-ingest)"

TRUSTED_PRODUCERS: dict[str, tuple[str, str]] = {
    "data.gov.ma": ("Portail Open Data Maroc", "ODbL (ouvert)"),
    "hcp.ma": ("Haut-Commissariat au Plan (HCP)", "Publique institutionnelle"),
    "bkam.ma": ("Bank Al-Maghrib", "Publique institutionnelle"),
    "centralbankofmorocco.ma": ("Bank Al-Maghrib (API)", "Conditions développeurs BAM"),
    "oc.gov.ma": ("Office des Changes", "Publique institutionnelle"),
    "finances.gov.ma": ("Ministère de l'Économie et des Finances (MEF)", "Publique institutionnelle"),
    "tgr.gov.ma": ("Trésorerie Générale du Royaume (TGR)", "Publique institutionnelle"),
    "conseil-concurrence.ma": ("Conseil de la Concurrence", "Publique institutionnelle"),
    "mtedd.gov.ma": ("Ministère de la Transition Énergétique (MTEDD)", "Publique institutionnelle"),
    "agriculture.gov.ma": ("MAPMDREF (Agriculture)", "Publique institutionnelle"),
    "onp.ma": ("Office National des Pêches (ONP)", "Publique institutionnelle"),
    "ammc.ma": ("AMMC", "Publique institutionnelle"),
    "anrt.ma": ("ANRT", "Publique institutionnelle"),
    "worldbank.org": ("Banque mondiale", "CC-BY 4.0"),
    "un.org": ("ONU / UN Comtrade", "Open data ONU"),
    "fao.org": ("FAO (FPMA / FAOSTAT)", "Open data FAO"),
    "oecd.org": ("OCDE (SDMX)", "Conditions OCDE"),
    "opendataforafrica.org": ("BAD (Africa Information Highway)", "Open data BAD"),
}

DOMAIN_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Inflation & prix", ("ipc", "ipp", "inflation", "cpi", "prix", "loyer", "cout de construction", "materiaux")),
    ("Change & monnaie", ("change", "devise", "monnaie", "credit", "m3", "taux", "bdt", "opcvm", "bourse")),
    ("Commerce extérieur", ("export", "import", "comext", "balance", "paiements", "ebops", "comtrade", "ide")),
    ("Finances publiques & dette", ("budget", "dette", "tresor", "finances publiques", "fiscal", "recette", "depense")),
    ("Emploi & marché du travail", ("emploi", "chomage", "salaire", "cnss", "population active")),
    ("Agriculture & alimentation", ("agriculture", "cereale", "cheptel", "peche", "halieutique", "alimentaire", "fao")),
    ("Carburants & énergie", ("carburant", "gasoil", "essence", "petrole", "brent", "energie", "hydrocarbure")),
    ("Macroéconomie & sectoriel", ("pib", "gdp", "comptes nationaux", "valeur ajoutee", "secteur", "tourisme", "ciment")),
]

FALSE_POSITIVE_PATTERNS: list[tuple[str, str]] = [
    (r"\bipc\b.*corruption|perception de la corruption", "Collision sigle IPC (Indice de Perception de la Corruption, hors prix)."),
    (r"march[eé]s?\s+publics?|achats?\s+publics?|appel[s]?\s+d.?offres?", "Commande publique / appels d'offres (hors prix et marchés économiques)."),
    (r"tribunaux?\s+de\s+commerce|cours?\s+d.?appel\s+de\s+commerce", "Statistiques judiciaires des tribunaux de commerce (hors flux commerciaux)."),
]


def infer_producer_and_license(domain: str) -> tuple[str, str]:
    d = domain.lower().lstrip("www.")
    for suffix, info in TRUSTED_PRODUCERS.items():
        if d == suffix or d.endswith("." + suffix):
            return info
    return (domain or "Inconnu", "Non précisée")


def infer_domain(text: str) -> str:
    low = text.lower()
    for dom, kws in DOMAIN_RULES:
        if any(kw in low for kw in kws):
            return dom
    return "Économie générale (à qualifier)"


def detect_false_positive(text: str) -> str | None:
    low = text.lower()
    for pat, reason in FALSE_POSITIVE_PATTERNS:
        if re.search(pat, low):
            return reason
    return None


def score_candidate(c: dict[str, Any]) -> tuple[int, list[str], int, list[str]]:
    """Return (score_pertinence, raisons_pertinence, score_fiabilite, raisons_fiabilite)."""
    title = str(c.get("title") or "")
    url = str(c.get("url") or "")
    ext = str(c.get("file_ext") or "").lower()
    official = bool(c.get("is_official_domain"))
    year = c.get("detected_year")
    http_status = c.get("http_status")

    p_score = 0
    p_reasons: list[str] = []
    kws = c.get("matched_keywords") or []
    if kws:
        pts = min(len(kws) * 10, 40)
        p_score += pts
        p_reasons.append(f"+{pts} mots-clés économiques ({', '.join(kws[:5])})")
    if ext in (".xlsx", ".xls", ".xlsm", ".csv"):
        p_score += 30
        p_reasons.append(f"+30 format tabulaire structuré ({ext})")
    elif ext in (".json", ".xml"):
        p_score += 25
        p_reasons.append(f"+25 format API structuré ({ext})")
    if year is not None and int(year) >= 2023:
        p_score += 20
        p_reasons.append(f"+20 données récentes ({year})")
    elif year is not None and int(year) >= 2020:
        p_score += 10
        p_reasons.append(f"+10 données 2020–2022 ({year})")

    f_score = 0
    f_reasons: list[str] = []
    if official:
        f_score += 50
        f_reasons.append("+50 domaine institutionnel officiel")
    if url.startswith("https://"):
        f_score += 20
        f_reasons.append("+20 transport HTTPS")
    if http_status is not None and 200 <= int(http_status) < 300:
        f_score += 20
        f_reasons.append(f"+20 accessible (HTTP {http_status})")
    elif http_status is None:
        f_score += 10
        f_reasons.append("+10 non sondé individuellement (issu d'un portail 200 OK)")
    else:
        f_reasons.append(f"+0 statut HTTP {http_status}")
    if "datagovma.webhi.net" in url:
        f_score = max(0, f_score - 50)
        f_reasons.append("-50 hôte legacy mort (datagovma.webhi.net)")

    return min(p_score, 100), p_reasons, min(f_score, 100), f_reasons


def group_key(url: str, title: str) -> str:
    """Group distributions/versions of the same dataset (e.g. _14.xlsx, _16.xlsx, MBP5/6)."""
    path = urlsplit(url).path.lower()
    stem = re.sub(r"_[0-9]+\.(xlsx?|csv)$", "", path)
    stem = re.sub(r"20[0-2][0-9]", "YYYY", stem)
    return hashlib.sha1(f"{urlsplit(url).netloc}:{stem}".encode("utf-8")).hexdigest()[:12]


def probe_worldbank_api(session: requests.Session) -> list[dict[str, Any]]:
    """Query World Bank API v2 for Morocco CPI & GDP metadata (no bulk download)."""
    items: list[dict[str, Any]] = []
    for ind, label in [
        ("FP.CPI.TOTL.ZG", "Banque mondiale — Inflation IPC annuelle Maroc (API v2)"),
        ("NY.GDP.MKTP.KD.ZG", "Banque mondiale — Croissance PIB réel Maroc (API v2)"),
        ("PA.NUS.FCRF", "Banque mondiale — Taux de change officiel LCU/USD Maroc (API v2)"),
    ]:
        url = f"https://api.worldbank.org/v2/country/MAR/indicator/{ind}?format=json&per_page=1"
        try:
            r = session.get(url, timeout=12)
            code = r.status_code
            year = None
            if code == 200:
                data = r.json()
                if isinstance(data, list) and len(data) > 1 and data[1]:
                    year = int(data[1][0].get("date")) if str(data[1][0].get("date", "")).isdigit() else None
            r.close()
            items.append(
                {
                    "url": url,
                    "domain": "api.worldbank.org",
                    "file_ext": ".json",
                    "title": label,
                    "is_official_domain": True,
                    "matched_keywords": ["maroc", "api", "inflation" if "CPI" in ind else "pib"],
                    "detected_year": year,
                    "http_status": code,
                    "discovery_methods": ["worldbank_api_v2"],
                    "notes": "API REST ouverte sans clé (CC-BY 4.0).",
                }
            )
        except Exception:
            pass
    return items


def main() -> None:
    run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    base_candidates_path = Path(r"c:\Users\laila\Downloads\projet\nyota-data\decouverte\candidates.json")
    raw_items: list[dict[str, Any]] = json.loads(base_candidates_path.read_text(encoding="utf-8"))

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    raw_items.extend(probe_worldbank_api(session))
    session.close()

    # Deduplicate by canonical URL & group versions
    seen_urls: dict[str, dict[str, Any]] = {}
    duplicates_removed = 0
    false_positives: list[dict[str, str]] = []
    inaccessible: list[dict[str, str]] = []

    for item in raw_items:
        url = str(item.get("url") or "").strip()
        if not url:
            continue
        if url in seen_urls:
            duplicates_removed += 1
            continue
        fp = detect_false_positive(f"{item.get('title', '')} {url}")
        if fp:
            false_positives.append({"url": url, "title": str(item.get("title") or ""), "raison": fp})
            continue
        if "datagovma.webhi.net" in url:
            inaccessible.append({"url": url, "title": str(item.get("title") or ""), "raison": "Hôte legacy injoignable (datagovma.webhi.net)."})
            continue
        seen_urls[url] = item

    groups: dict[str, list[str]] = defaultdict(list)
    queue: list[dict[str, Any]] = []

    for url, item in seen_urls.items():
        dom_host = str(item.get("domain") or urlsplit(url).hostname or "")
        producer, lic = infer_producer_and_license(dom_host)
        dom_theme = infer_domain(f"{item.get('title', '')} {url} {' '.join(item.get('matched_keywords') or [])}")
        p_score, p_reasons, f_score, f_reasons = score_candidate(item)
        g_id = group_key(url, str(item.get("title") or ""))
        groups[g_id].append(url)

        queue.append(
            {
                "id_candidat": hashlib.sha1(url.encode("utf-8")).hexdigest()[:10],
                "groupe_version": g_id,
                "statut_validation": "EN_ATTENTE_VALIDATION",
                "autorise_pour_collecte": False,
                "valide_par": "",
                "date_validation": "",
                "motif_rejet": "",
                "url": url,
                "titre": str(item.get("title") or url),
                "producteur": producer,
                "domaine": dom_theme,
                "couverture": "Maroc (nationale/régionale)",
                "format": str(item.get("file_ext") or ""),
                "licence": lic,
                "fraicheur_annee": item.get("detected_year"),
                "score_pertinence": p_score,
                "raisons_pertinence": "; ".join(p_reasons),
                "score_fiabilite": f_score,
                "raisons_fiabilite": "; ".join(f_reasons),
                "methodes_decouverte": ", ".join(item.get("discovery_methods") or []),
                "decouvert_le_utc": run_at,
            }
        )

    queue.sort(key=lambda x: (-(x["score_pertinence"] + x["score_fiabilite"]), x["domaine"], x["url"]))

    # Write JSON queue
    (OUT_DIR / "candidats_a_valider.json").write_text(
        json.dumps(
            {
                "run_at_utc": run_at,
                "regle_securite": "Aucun candidat avec statut_validation != VALIDE ne peut être utilisé pour une collecte.",
                "stats": {
                    "total_brut": len(raw_items),
                    "doublons_url_supprimes": duplicates_removed,
                    "faux_positifs_ecartes": len(false_positives),
                    "inaccessibles_ecartes": len(inaccessible),
                    "candidats_en_attente": len(queue),
                    "groupes_versions": len(groups),
                },
                "faux_positifs": false_positives,
                "inaccessibles": inaccessible,
                "candidats": queue,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Write CSV queue for human review in Excel
    csv_cols = [
        "id_candidat", "statut_validation", "autorise_pour_collecte", "motif_rejet",
        "score_pertinence", "score_fiabilite", "domaine", "producteur", "format",
        "fraicheur_annee", "licence", "titre", "url", "raisons_pertinence", "raisons_fiabilite",
    ]
    with (OUT_DIR / "candidats_a_valider.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols, delimiter=";")
        w.writeheader()
        for row in queue:
            w.writerow({k: row[k] for k in csv_cols})

    # Write Markdown report
    md = [
        "# File de découverte automatique de nouvelles sources (Nyota)",
        "",
        f"> **Exécution reproductible (UTC)** : `{run_at}`  ",
        "> **Garde-fou** : **aucun candidat ci-dessous n’est validé ni utilisé pour une collecte** (`statut_validation = EN_ATTENTE_VALIDATION`, `autorise_pour_collecte = false`).",
        "",
        "## Synthèse de la passe de découverte",
        "",
        "| Indicateur | Valeur |",
        "|---|---:|",
        f"| Sources brutes analysées | **{len(raw_items)}** |",
        f"| Doublons d’URL exacts supprimés | **{duplicates_removed}** |",
        f"| Faux positifs écartés (avec motif) | **{len(false_positives)}** |",
        f"| Sources inaccessibles écartées | **{len(inaccessible)}** |",
        f"| **Candidats uniques en attente de validation humaine** | **{len(queue)}** |",
        f"| Groupes de versions / distributions | **{len(groups)}** |",
        "",
        "## Top 20 des candidats proposés à la validation humaine",
        "",
        "| Pertinence | Fiabilité | Domaine | Producteur | Format | Année | Titre | URL | Statut |",
        "|---:|---:|---|---|---|---:|---|---|---|",
    ]
    for row in queue[:20]:
        yr = row["fraicheur_annee"] if row["fraicheur_annee"] is not None else "n/a"
        title = row["titre"].replace("|", "\\|")[:80]
        md.append(
            f"| {row['score_pertinence']} | {row['score_fiabilite']} | {row['domaine']} | {row['producteur']} | {row['format']} | {yr} | {title} | [lien]({row['url']}) | `{row['statut_validation']}` |"
        )
    md.extend(
        [
            "",
            "## Fichiers générés pour le workflow de validation",
            "- `candidats_a_valider.csv` — à ouvrir dans Excel pour passer `statut_validation` à `VALIDE` ou `REJETE` (avec `motif_rejet`).",
            "- `candidats_a_valider.json` — trace complète versionnable (scores, raisons explicites, groupes de versions, faux positifs et rejets).",
        ]
    )
    (OUT_DIR / "rapport-decouverte-candidats.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Done: {len(queue)} candidates queued for human validation.")


if __name__ == "__main__":
    main()
