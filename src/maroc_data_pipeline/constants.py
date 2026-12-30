from __future__ import annotations

DEFAULT_SPREADSHEET_ID = "13neJ8SI5Exp2bPQJiXl7S598pKbsU2D_FXNG02CYFlE"
DEFAULT_DRIVE_FOLDER_ID = "1qGZfKOfHW-NxaM0CoHYWrfgK7LSt4YW_"

ARCHIVE_NAMES = (
    "01_data_gov_maroc.zip",
    "02_csv_prets_maroc.zip",
    "03_institutions_international.zip",
)

SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"

# Spreadsheet tables begin below the title, description and link rows.
SHEET_HEADER_SCAN_ROWS = 20
RESOURCE_SHEET = "Ressources"
CSV_SHEET = "CSV & formats"
SOURCE_REGISTER_SHEET = "Registre"
DATA_GOV_CATALOG_SHEET = "Jeux data.gov.ma"

AUTOMATION_NOTE_MARKER = "\n\n[Collecte pipeline]"

# A run must not unpack unbounded archives or accept oversized source files.
DEFAULT_MAX_DOWNLOAD_BYTES = 300 * 1024 * 1024
MAX_BASELINE_UNPACKED_BYTES = 2 * 1024 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 20_000
