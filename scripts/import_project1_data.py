"""Import the combined dataset (one row per plot) from a local checkout of maize-yield-optimization.

This repository starts where project 1 ends: it reuses project 1's audited, cleaned and flagged
data rather than redoing that work. The script runs project 1's own data step and saves the result.

    python scripts/import_project1_data.py --data sample   # synthetic sample -> 01_Data/sample/ (committed)
    python scripts/import_project1_data.py --data raw      # real trial data  -> 01_Data/raw/    (git-ignored)

Project 1 is looked for next to this repository. Point elsewhere with --project1 or MAIZE_P1_DIR.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", choices=["raw", "sample"], default="sample")
    parser.add_argument("--project1", type=Path, default=config.PROJECT1_DIR,
                        help="path to a maize-yield-optimization checkout")
    args = parser.parse_args()

    p1 = args.project1.resolve()
    if not (p1 / "src" / "maize" / "data.py").exists():
        sys.exit(f"Project 1 not found at {p1}. Clone maize-yield-optimization there or pass --project1.")
    sys.path.insert(0, str(p1 / "src"))
    from maize import data as p1_data  # project 1's cleaning and integration code

    if args.data == "raw":
        _, combined = p1_data.build_combined("raw")  # includes CHIRPS / SoilGrids if fetched
    else:
        # No enrichment for the synthetic sample: its coordinates are made up, so rainfall and
        # soil looked up at them would mean nothing (project 1 README, "About the limits").
        src = p1_data.load_sources("sample")
        combined = p1_data.integrate(p1_data.clean_field(src["field"]), p1_data.clean_plot(src["plot"]),
                                     p1_data.clean_soil(src["soil"]), {})
    combined = combined[p1_data.public_columns(combined)]

    out_dir = config.RAW_DIR if args.data == "raw" else config.SAMPLE_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / config.INPUT_FILE
    combined.to_csv(out, index=False)
    print(f"Saved {len(combined)} plots x {combined.shape[1]} columns to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
