from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any
from urllib.parse import urlsplit


class SourceFormat(str, Enum):
    API = "API"
    CSV = "CSV"
    XLSX = "XLSX"
    PDF = "PDF"
    HTML = "HTML"


class SourceStatus(str, Enum):
    ACTIF = "ACTIF"
    INACTIF = "INACTIF"
    EN_ATTENTE = "EN_ATTENTE"
    OBSOLETE = "OBSOLETE"


class CollectionState(str, Enum):
    PLANIFIEE = "planifiée"
    EN_COURS = "en_cours"
    REUSSIE = "réussie"
    PARTIELLE = "partielle"
    ECHOUEE = "échouée"
    OBSOLETE = "obsolète"


class SchemaCompatibility(str, Enum):
    BACKWARD = "BACKWARD"
    FULL = "FULL"
    BREAKING_MAJOR = "BREAKING_MAJOR"


class ContractValidationError(ValueError):
    """Raised when a source, dataset, distribution, version, or run violates the contract."""


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", (value or "").strip().lower()).strip("_")
    if not cleaned:
        raise ContractValidationError("Identifiant source/dataset vide.")
    return cleaned


def make_source_id(producer_code: str) -> str:
    return f"src_{_slugify(producer_code)}"


def make_dataset_id(source_id: str, dataset_slug: str) -> str:
    if not source_id.startswith("src_"):
        raise ContractValidationError(f"source_id invalide: {source_id!r}")
    return f"ds_{source_id[4:]}_{_slugify(dataset_slug)}"


def make_distribution_id(dataset_id: str, fmt: SourceFormat, url: str) -> str:
    if not dataset_id.startswith("ds_"):
        raise ContractValidationError(f"dataset_id invalide: {dataset_id!r}")
    url_hash = hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:8]
    return f"dist_{dataset_id[3:]}_{fmt.value.lower()}_{url_hash}"


def make_version_id(distribution_id: str, captured_at_utc: str, sha256_hex: str) -> str:
    if not distribution_id.startswith("dist_"):
        raise ContractValidationError(f"distribution_id invalide: {distribution_id!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", sha256_hex.lower()):
        raise ContractValidationError("Empreinte SHA-256 invalide (64 hexadécimaux attendus).")
    compact_ts = re.sub(r"[-:]", "", captured_at_utc.strip())
    return f"ver_{distribution_id[5:]}_{compact_ts}_{sha256_hex.lower()[:8]}"


@dataclass(frozen=True)
class SourceMetadata:
    source_id: str
    dataset_id: str
    distribution_id: str
    producteur: str
    url: str
    format: SourceFormat
    licence: str
    couverture: str
    fraicheur: str
    frequence: str
    statut: SourceStatus

    def validate(self) -> None:
        required = {
            "producteur": self.producteur,
            "url": self.url,
            "licence": self.licence,
            "couverture": self.couverture,
            "fraicheur": self.fraicheur,
            "frequence": self.frequence,
        }
        for field_name, val in required.items():
            if not (val or "").strip():
                raise ContractValidationError(f"Métadonnée obligatoire manquante: {field_name}")
        parts = urlsplit(self.url.strip())
        if parts.scheme.lower() != "https" or not parts.hostname:
            raise ContractValidationError(f"URL HTTPS absolue requise: {self.url!r}")
        if not isinstance(self.format, SourceFormat):
            raise ContractValidationError(f"Format non supporté: {self.format!r}")
        if not isinstance(self.statut, SourceStatus):
            raise ContractValidationError(f"Statut invalide: {self.statut!r}")

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["format"] = self.format.value
        d["statut"] = self.statut.value
        return d


@dataclass(frozen=True)
class ProvenanceRecord:
    url: str
    date_utc: str
    empreinte_sha256: str
    parseur: str
    transformation: str
    preuve: str

    def validate(self) -> None:
        for name in ("url", "date_utc", "parseur", "transformation", "preuve"):
            if not (getattr(self, name) or "").strip():
                raise ContractValidationError(f"Champ de provenance obligatoire manquant: {name}")
        if not re.fullmatch(r"[0-9a-f]{64}", self.empreinte_sha256.lower()):
            raise ContractValidationError("Empreinte SHA-256 invalide dans la provenance.")


@dataclass(frozen=True)
class QualityRules:
    min_rows: int = 1
    required_columns: tuple[str, ...] = ()
    schema_version: str = "1.0.0"
    compatibility: SchemaCompatibility = SchemaCompatibility.BACKWARD
    allow_null_rate: float = 0.05

    def validate_payload(self, *, row_count: int, columns: set[str], null_rate: float = 0.0) -> None:
        if row_count < self.min_rows:
            raise ContractValidationError(f"Nombre de lignes insuffisant: {row_count} < {self.min_rows}")
        missing = [c for c in self.required_columns if c not in columns]
        if missing:
            raise ContractValidationError(f"Colonnes obligatoires absentes: {missing}")
        if null_rate > self.allow_null_rate:
            raise ContractValidationError(f"Taux de valeurs nulles trop élevé: {null_rate:.3f} > {self.allow_null_rate:.3f}")


@dataclass
class CollectionRun:
    run_id: str
    distribution_id: str
    state: CollectionState
    version_id: str | None = None
    previous_version_id: str | None = None
    provenance: ProvenanceRecord | None = None
    error_reason: str = ""
    replay_token: str = ""
    items_expected: int = 0
    items_collected: int = 0

    def validate(self) -> None:
        if self.state in (CollectionState.PARTIELLE, CollectionState.ECHOUEE):
            if not self.error_reason.strip():
                raise ContractValidationError("Une collecte partielle ou échouée doit fournir error_reason.")
            if not self.replay_token.strip():
                raise ContractValidationError("Une collecte partielle ou échouée doit fournir replay_token pour être rejouable.")
        if self.state == CollectionState.REUSSIE:
            if not self.version_id:
                raise ContractValidationError("Une collecte réussie doit produire un version_id.")
            if self.provenance is None:
                raise ContractValidationError("Une collecte réussie doit inclure un ProvenanceRecord.")
            self.provenance.validate()
            if self.previous_version_id and self.previous_version_id == self.version_id:
                raise ContractValidationError("Une nouvelle version ne doit jamais écraser version_id précédente.")
