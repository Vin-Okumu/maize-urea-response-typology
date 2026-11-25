"""Paths, treatment definitions, feature sets and the thresholds set in the project charter."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "01_Data"
RAW_DIR = DATA_DIR / "raw"            # real combined dataset imported from project 1 (never committed)
SAMPLE_DIR = DATA_DIR / "sample"      # synthetic combined dataset (committed)
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DIR = DATA_DIR / "external"
INPUT_FILE = "combined_dataset.csv"   # one row per plot, produced by project 1's pipeline

# Where to find a local checkout of project 1 (used only by scripts/import_project1_data.py)
PROJECT1_DIR = Path(os.environ.get("MAIZE_P1_DIR", ROOT.parent / "maize-yield-optimization"))

ORGANIZATION = "Evergreen"

# --------------------------------------------------------------------------- treatments
# Same coding as maize-yield-optimization (src/maize/config.py). A is the baseline.
TREATMENTS = [
    "Urea 0.5Kg/Are(V6)",
    "Urea1kg/Are(Planting+V6)",
    "Urea 1kg/Are(V6 + V10)",
    "Urea 1kg/Are(V6)",
]
BASELINE = TREATMENTS[0]
PROJECT1_RECOMMENDATION = "Urea 1kg/Are(V6)"
TREATMENT_CODES = dict(zip(TREATMENTS, "ABCD"))
TREATMENT_LABELS = {
    "Urea 0.5Kg/Are(V6)": "A: 50 kg/ha, all at V6",
    "Urea1kg/Are(Planting+V6)": "B: 100 kg/ha, planting + V6",
    "Urea 1kg/Are(V6 + V10)": "C: 100 kg/ha, V6 + V10",
    "Urea 1kg/Are(V6)": "D: 100 kg/ha, all at V6",
}
EXTRA_UREA_KGHA = {t: (0 if t == BASELINE else 50) for t in TREATMENTS}

SEASONS = ["21A", "22A", "22B"]
MEGA_ENVIRONMENTS = ["Highlands", "Low-Mid-Dry", "Low-Mid-Wet", "Transitional"]

# --------------------------------------------------------------------------- field features
# Charter section 5 and decision D1: a core set collected every season, and an
# extended set (more detail, but missing in later seasons) used as a sensitivity check.
CORE_NUMERIC = ["alt_clean", "slope"]
CORE_CATEGORICAL = ["landscape_pos", "soil_color", "fert_rank"]
EXTENDED_CATEGORICAL = ["slope_pos", "soil_depth", "rockness"]
# Decision D3: agro-zone is nested in mega-environment, so it is kept separate and
# added to the clustering only if D3 says so. Both are always used for comparison.
AGZONE = "agzone"
COMPARISON_LABELS = ["meg_env", "agzone"]

FIELD_ID = "field_season_id"
FIELD_COLUMNS = (
    ["block_id", "season", "district", "meg_env", AGZONE]
    + CORE_NUMERIC + CORE_CATEGORICAL + EXTENDED_CATEGORICAL
    + ["flag_implausible_altitude"]
)

# --------------------------------------------------------------------------- charter thresholds
N_TYPES_RANGE = (3, 6)          # objective 1 success measure
STABILITY_TARGET_JACCARD = 0.75  # objective 1 success measure
STABILITY_GATE_JACCARD = 0.60    # phase 3 gate: below this for every candidate, drop clustering
MIN_TYPE_SIZE = 30               # smaller types are flagged for new trials (objective 3)
VCR_THRESHOLD = 2.0              # common adoption rule of thumb, as in project 1
TARGETING_MIN_GAIN = 0.10        # decision D4 (proposed): targeted net benefit >= 10% higher

RANDOM_STATE = 42
CV_FOLDS = 5
N_BOOTSTRAP = 200


# --------------------------------------------------------------------------- prices
@dataclass(frozen=True)
class PriceScenario:
    """Prices for the value-cost ratio, in Rwandan francs (RWF). Same scenarios as project 1."""
    name: str
    urea_rwf_per_kg: float
    maize_rwf_per_kg: float
    source: str


PRICE_SCENARIOS = [
    PriceScenario(
        "Trial period, subsidised urea (2022)", 754, 237,
        "Urea farmer price RWF 754/kg after subsidy (AGRA Price & Policy Monitor, Aug 2022); "
        "maize farm-gate floor RWF 237/kg (MINICOM, Feb 2022)",
    ),
    PriceScenario(
        "Trial period, unsubsidised urea (2022)", 1257, 237,
        "Urea market price RWF 1,257/kg before subsidy (AGRA, Aug 2022); maize RWF 237/kg",
    ),
    PriceScenario(
        "Current, subsidised urea (2026)", 1090, 400,
        "Urea farmer price RWF 1,090/kg after 45% subsidy (New Times, Jul 2026); "
        "maize farm-gate minimum RWF 400/kg (MINICOM, 2024)",
    ),
]

# Colour slots (same validated categorical palette as project 1)
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]


# --------------------------------------------------------------------------- data source and outputs
def data_mode() -> str:
    """Return 'raw' when the real combined dataset is present locally, otherwise 'sample'.

    Override with the environment variable MAIZE_DATA=raw|sample.
    """
    forced = os.environ.get("MAIZE_DATA", "").strip().lower()
    if forced in {"raw", "sample"}:
        return forced
    return "raw" if (RAW_DIR / INPUT_FILE).exists() else "sample"


@dataclass(frozen=True)
class OutputPaths:
    processed: Path
    figures: Path
    tables: Path
    tools: Path

    def make(self) -> "OutputPaths":
        for p in (self.processed, self.figures, self.tables, self.tools):
            p.mkdir(parents=True, exist_ok=True)
        return self


def output_paths() -> OutputPaths:
    """Results go to the report folders. Published results come from the synthetic sample."""
    return OutputPaths(
        processed=PROCESSED_DIR,
        figures=ROOT / "03_Report" / "figures",
        tables=ROOT / "03_Report" / "tables",
        tools=ROOT / "03_Report" / "decision_tool",
    ).make()
