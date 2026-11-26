"""Run the analysis end to end.

    python run_pipeline.py                 # real data if 01_Data/raw/ has it, else the synthetic sample
    python run_pipeline.py --data sample   # force the synthetic sample
    python run_pipeline.py --fast          # skip the bootstrap validation step

Steps follow the project charter: prepare -> typology -> validate -> response by type
-> response by field -> targeting economics -> classifier and decision tool.
Steps not built yet are listed and skipped; each is added once its notebook is final.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

PLANNED_STEPS = [
    ("4. Response by field type", "notebook 04"),
    ("5. Response by field", "notebook 05"),
    ("6. Targeting economics", "notebook 06"),
    ("7. Classifier and decision tool", "notebook 07"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Evergreen field typology and Urea-response pipeline")
    parser.add_argument("--data", choices=["raw", "sample"], help="data source (default: auto)")
    parser.add_argument("--fast", action="store_true", help="skip the bootstrap validation (a few minutes)")
    args = parser.parse_args()
    if args.data:
        os.environ["MAIZE_DATA"] = args.data

    from typology import config, data

    mode = config.data_mode()
    out = config.output_paths()
    label = "confidential trial data" if mode == "raw" else "synthetic sample data"
    t0 = time.time()

    def step(msg: str) -> None:
        print(f"[{time.time() - t0:5.1f}s] {msg}", flush=True)

    step(f"Data source: {label} ({data.input_path(mode).relative_to(ROOT)})")

    # 1. Prepare -----------------------------------------------------------------
    combined = data.load_combined(mode)
    fields = data.field_table(combined)
    responses = data.response_table(combined)
    fields.to_csv(out.processed / "field_table.csv", index=False)
    responses.to_csv(out.processed / "field_response.csv", index=False)
    step(f"1. Prepare: {len(fields)} field-seasons, {len(responses)} with treatment yields")

    # 1b. Feature design (notebook 01) -------------------------------------------------
    from typology import typology as ty

    coverage = ty.feature_coverage(fields)
    d1 = ty.choose_feature_set(coverage)
    merges = ty.propose_merges(ty.category_frequencies(fields))
    overlap = ty.agzone_overlap(fields)
    fields = ty.fill_altitude(fields)
    feature_tables = {}
    for name in ("core", "extended"):
        feature_tables[name] = ty.feature_matrix(fields, merges, name, include_agzone=overlap["include_agzone"])
        feature_tables[name].to_csv(out.processed / f"field_features_{name}.csv", index=False)
    step(f"1b. Features: main set '{d1['main_feature_set']}', agro-zone included: {overlap['include_agzone']}")

    # 2. Field typology (notebook 02) ------------------------------------------------------
    X = ty.clustering_frame(feature_tables[d1["main_feature_set"]], include_agzone=overlap["include_agzone"])
    D = ty.gower_distance(X)
    coords, _ = ty.famd_coordinates(X)
    candidates, labels = ty.fit_candidates(X, D, coords)
    candidates = ty.shortlist(candidates)
    candidates.to_csv(out.tables / "nb02_typology_candidates.csv", index=False)
    short = candidates.loc[candidates["shortlisted"]].sort_values("rank")["candidate"].tolist()
    step(f"2. Field typology: {len(candidates)} candidates, shortlisted {', '.join(short)}")

    # 3. Typology validation (notebook 03) -------------------------------------------------
    if args.fast:
        step("3. Typology validation: skipped (--fast)")
    else:
        import json

        info = feature_tables[d1["main_feature_set"]].set_index(config.FIELD_ID).loc[X.index]
        sl = candidates.loc[candidates["shortlisted"]].sort_values("rank")
        sl_records = [{"candidate": r.candidate, "method": r.method, "k": int(r.k)} for r in sl.itertuples()]
        v = ty.validate_shortlist(X, D, sl_records, labels, info["season"], info[config.AGZONE].to_numpy(),
                                  info["meg_env"].to_numpy())
        v["stability"].to_csv(out.tables / "nb03_stability.csv", index=False)
        v["holdout"].to_csv(out.tables / "nb03_season_holdout.csv", index=False)
        v["comparison"].to_csv(out.tables / "nb03_comparators.csv", index=False)
        (out.tables / "nb03_gate.json").write_text(json.dumps(v["gate"], indent=2, default=float))
        step(f"3. Typology validation: {v['gate']['outcome']}; forward: {v['gate']['forward']}")

    for name, source in PLANNED_STEPS:
        step(f"{name}: not built yet ({source})")


if __name__ == "__main__":
    main()
