"""Run the analysis end to end.

    python run_pipeline.py                 # real data if 01_Data/raw/ has it, else the synthetic sample
    python run_pipeline.py --data sample   # force the synthetic sample
    python run_pipeline.py --fast          # skip the slow steps (bootstrap validation, power simulation)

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
    ("7. Classifier and decision tool", "notebook 07"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Evergreen field typology and Urea-response pipeline")
    parser.add_argument("--data", choices=["raw", "sample"], help="data source (default: auto)")
    parser.add_argument("--fast", action="store_true", help="skip the bootstrap validation and the power simulation")
    args = parser.parse_args()
    if args.data:
        os.environ["MAIZE_DATA"] = args.data

    import numpy as np
    import pandas as pd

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
        gate = v["gate"]
        typ = info[["season", "meg_env", config.AGZONE]].copy()
        typ["field_type"] = labels[gate["forward"]] if gate["typology_adds_value"] else np.nan
        typ["field_type_source"] = (gate["forward"] if gate["typology_adds_value"]
                                    else "none (gate outcome: " + gate["outcome"] + ")")
        typ.reset_index().to_csv(out.processed / "field_typology.csv", index=False)
        step(f"3. Typology validation: {gate['outcome']}; forward: {gate['forward']}")

    # 4. Response by field type (notebook 04) -----------------------------------------------
    from typology import response as rs

    typology_path = out.processed / "field_typology.csv"
    if not typology_path.exists():
        step("4. Response by field type: skipped (no field_typology.csv; run without --fast once)")
    else:
        df = rs.response_frame(combined, pd.read_csv(typology_path))
        df_x = df[~df["flag_implausible_yield"]]
        tests, gains, groupings = [], [], []
        for label, d in (("all plots (main)", df), ("without flagged plot", df_x)):
            main_t, beyond_t = rs.interaction_test(d, "field_type"), rs.added_beyond(d)
            tests += [{"data": label, "test": "field type x treatment", **{k: main_t[k] for k in ("lr_statistic", "df", "p_value")}},
                      {"data": label, "test": "field type x treatment beyond mega-environment",
                       **{k: beyond_t[k] for k in ("lr_statistic", "df", "p_value")}}]
            gains.append(rs.gains_by_group(d, "field_type").assign(data=label))
            groupings.append(rs.compare_groupings(d).assign(data=label))
        tests = pd.DataFrame(tests)
        # same row order as notebook 04 (main test for both data versions, then the nested test)
        tests = tests.sort_values("test", kind="stable", key=lambda s: s.str.contains("beyond")).reset_index(drop=True)
        tests.to_csv(out.tables / "nb04_interaction_tests.csv", index=False)
        pd.concat(gains).to_csv(out.tables / "nb04_response_by_type.csv", index=False)
        pd.concat(groupings).to_csv(out.tables / "nb04_grouping_comparison.csv", index=False)
        p_main = tests.loc[0, "p_value"]
        p_excl = tests.loc[1, "p_value"]
        step(f"4. Response by field type: field type x treatment p = {p_main:.3f} (without flagged plot {p_excl:.3f})")

        # 5. Response by field (notebook 05) ------------------------------------------------
        if args.fast:
            step("5a. Power simulation: skipped (--fast)")
        else:
            power = rs.power_summary(rs.power_simulation(df_x))
            power.to_csv(out.tables / "nb05_power.csv", index=False)
            mdd = rs.minimum_detectable(power)
            step(f"5a. Power simulation: false-positive rate {power.loc[0, 'power']:.0%}, "
                 f"minimum detectable difference {mdd:.2f} t/ha")
        Xf = rs.cate_design(feature_tables["core"])
        sim = rs.field_level_analysis(rs.inject_known_response(df_x, 1.0), Xf)
        real = rs.field_level_analysis(df, Xf)
        verdict = ("real differences" if real["heterogeneity"] else "no real differences") + (
            "" if sim["heterogeneity"] else " (uninformative: method check failed at +1.0 t/ha)")
        step(f"5b. Response by field: {verdict}")

        # 6. Targeting economics (notebook 06) ------------------------------------------------
        from typology import advisory as av

        gains = av.field_gains(responses, pd.read_csv(typology_path))
        vcr = av.vcr_by_type(gains)
        vcr.to_csv(out.tables / "nb06_vcr_by_type.csv", index=False)
        policies = pd.concat([av.compare_policies(gains, Xf, s)[1] for s in config.PRICE_SCENARIOS], ignore_index=True)
        policies.to_csv(out.tables / "nb06_policy_comparison.csv", index=False)
        current = policies[policies["scenario"] == av.CURRENT_SCENARIO]
        d4 = av.d4_decision(current, vcr)
        step(f"6. Targeting economics: best targeted rule {d4['best_targeted_vs_D_pct']:+.1f}% vs D everywhere; "
             f"targeting worth it (D4): {d4['targeting_worth_it']}")

    for name, source in PLANNED_STEPS:
        step(f"{name}: not built yet ({source})")


if __name__ == "__main__":
    main()
