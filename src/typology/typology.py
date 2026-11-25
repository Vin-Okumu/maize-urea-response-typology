"""Objective 1: field typology (notebooks 01-03, charter phases 1-3).

Phase 1 (notebook 01, feature design) is built. Phases 2-3 are planned functions,
built and tested in their notebooks first, then moved here.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import adjusted_rand_score

from . import config

CATEGORICAL = config.CORE_CATEGORICAL + config.EXTENDED_CATEGORICAL
FEATURE_SETS = {
    "core": config.CORE_NUMERIC + config.CORE_CATEGORICAL,
    "extended": config.CORE_NUMERIC + config.CORE_CATEGORICAL + config.EXTENDED_CATEGORICAL,
}


# =========================================================================== phase 1: feature design
def seasons_per_field(fields: pd.DataFrame) -> pd.DataFrame:
    """How many fields (block_id) appear in 1, 2 or 3 seasons."""
    counts = fields.groupby("block_id")["season"].nunique().value_counts().sort_index()
    return counts.rename_axis("seasons_per_field").rename("fields").reset_index()


def missingness_by_season(fields: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Share of fields missing each column, by season and overall (rows = columns)."""
    by_season = fields.groupby("season")[columns].agg(lambda s: s.isna().mean()).T
    by_season = by_season.reindex(columns=[s for s in config.SEASONS if s in by_season.columns])
    by_season["all seasons"] = fields[columns].isna().mean()
    return by_season


def feature_coverage(fields: pd.DataFrame) -> pd.DataFrame:
    """Fields with complete data under each feature set, overall and by season.

    Altitude is left out of the check because the three flagged altitudes are filled
    (``fill_altitude``), so altitude never removes a field.
    """
    rows = []
    for name, cols in FEATURE_SETS.items():
        cols = [c for c in cols if c != "alt_clean"]
        complete = fields[cols].notna().all(axis=1)
        row = {"feature_set": name, "fields_complete": int(complete.sum()),
               "fields_total": len(fields), "share_complete": complete.mean()}
        for season in config.SEASONS:
            row[f"complete_{season}"] = int(complete[fields["season"] == season].sum())
        rows.append(row)
    return pd.DataFrame(rows)


def choose_feature_set(coverage: pd.DataFrame) -> dict:
    """Decision D1: the extended set is the main set only if it keeps >= 80% of fields
    and has complete fields in every season. Otherwise core is main, extended is the check."""
    ext = coverage.set_index("feature_set").loc["extended"]
    every_season = all(ext[f"complete_{s}"] > 0 for s in config.SEASONS)
    passes = (ext["share_complete"] >= config.EXTENDED_MIN_SHARE) and every_season
    return {
        "main_feature_set": "extended" if passes else "core",
        "sensitivity_feature_set": "core" if passes else "extended",
        "extended_share_complete": float(ext["share_complete"]),
        "extended_has_every_season": bool(every_season),
    }


def category_frequencies(fields: pd.DataFrame, variables: list[str] | None = None) -> pd.DataFrame:
    """Fields per level of each categorical variable, with the pre-set rarity rule applied."""
    rows = []
    for var in variables or CATEGORICAL:
        counts = fields[var].value_counts()
        n = counts.sum()
        for level, k in counts.items():
            rows.append({"variable": var, "level": level, "fields": int(k), "share": k / n,
                         "rare": bool(k / n < config.RARE_SHARE or k < config.RARE_MIN_FIELDS)})
    return pd.DataFrame(rows)


def _is_rare(k: int, n: int) -> bool:
    return k / n < config.RARE_SHARE or k < config.RARE_MIN_FIELDS


def propose_merges(freq: pd.DataFrame) -> pd.DataFrame:
    """Apply the family rule (config.CATEGORY_FAMILIES): if any level of a family is rare,
    merge the whole family into one level. A level still rare afterwards is referred to the
    agronomists. Raises if the data has a level no family covers."""
    rows = []
    for var, families in config.CATEGORY_FAMILIES.items():
        f = freq[freq["variable"] == var].set_index("level")
        if f.empty:
            continue
        covered = {lvl for levels in families.values() for lvl in levels}
        unknown = set(f.index) - covered
        if unknown:
            raise ValueError(f"{var}: levels {sorted(unknown)} are not in any family")
        n = int(f["fields"].sum())
        for family, levels in families.items():
            present = [lvl for lvl in levels if lvl in f.index]
            if not present:
                continue
            merge = len(present) > 1 and bool(f.loc[present, "rare"].any())
            family_fields = int(f.loc[present, "fields"].sum())
            for lvl in present:
                k = family_fields if merge else int(f.loc[lvl, "fields"])
                rows.append({
                    "variable": var, "level": lvl, "fields": int(f.loc[lvl, "fields"]),
                    "rare": bool(f.loc[lvl, "rare"]), "family": family, "merged": merge,
                    "merged_level": family if merge else lvl, "merged_level_fields": k,
                    "still_rare": _is_rare(k, n),
                })
    out = pd.DataFrame(rows)
    out["action"] = np.select(
        [out["still_rare"], out["merged"]],
        ["refer to agronomists (still rare)", "merge into family"], default="keep")
    return out


def merge_map(merges: pd.DataFrame) -> dict[str, dict[str, str]]:
    """{variable: {original level: merged level}} from ``propose_merges``."""
    return {var: dict(zip(g["level"], g["merged_level"])) for var, g in merges.groupby("variable")}


def agzone_overlap(fields: pd.DataFrame) -> dict:
    """How far agro-zone repeats mega-environment, and decision D3.

    ARI = 1 means the two groupings are identical; 0 means no more agreement than chance.
    Cramér's V measures the strength of association in the cross-tabulation.
    """
    df = fields.dropna(subset=["meg_env", config.AGZONE])
    table = pd.crosstab(df[config.AGZONE], df["meg_env"])
    ari = adjusted_rand_score(df["meg_env"], df[config.AGZONE])
    cramers_v = stats.contingency.association(table.to_numpy(), method="cramer")
    spans = (table > 0).sum(axis=1)
    return {
        "crosstab": table,
        "ari": float(ari),
        "cramers_v": float(cramers_v),
        "agzones_in_several_meg_env": sorted(spans[spans > 1].index),
        "include_agzone": bool(ari < config.AGZONE_MAX_ARI),
    }


def fill_altitude(fields: pd.DataFrame) -> pd.DataFrame:
    """Add ``alt_feature``: altitude with flagged GPS errors filled by the cell median,
    else the district median, plus ``alt_imputed`` and ``alt_fill_source``. Original columns kept."""
    out = fields.copy()
    cell_median = out.groupby("cell")["alt_clean"].transform("median")
    district_median = out.groupby("district")["alt_clean"].transform("median")
    missing = out["alt_clean"].isna()
    out["alt_feature"] = out["alt_clean"].fillna(cell_median).fillna(district_median)
    out["alt_imputed"] = missing & out["alt_feature"].notna()
    out["alt_fill_source"] = np.select(
        [~missing, missing & cell_median.notna(), missing & district_median.notna()],
        ["measured", "cell median", "district median"], default="not filled")
    return out


def fert_rank_vs_soil(fields: pd.DataFrame, soil: pd.DataFrame) -> pd.DataFrame:
    """Does the farmer's fertility rating line up with soil measurements?

    For each soil measure: fields with data, median per rating level, Kruskal-Wallis test
    across levels, and Spearman correlation with the ordered rating.
    """
    df = fields[[config.FIELD_ID, "fert_rank"]].merge(soil, on=config.FIELD_ID, how="left")
    rank_code = df["fert_rank"].map({lvl: i for i, lvl in enumerate(config.FERT_RANK_ORDER)})
    measures = [c for c in soil.columns if c in ("pH",) or c.startswith("sg_")]
    rows = []
    for m in measures:
        ok = df[m].notna() & rank_code.notna()
        groups = [df.loc[ok & (df["fert_rank"] == lvl), m] for lvl in config.FERT_RANK_ORDER]
        groups_nonempty = [g for g in groups if len(g) > 0]
        kw = stats.kruskal(*groups_nonempty) if len(groups_nonempty) > 1 else (np.nan, np.nan)
        rho = stats.spearmanr(rank_code[ok], df.loc[ok, m])
        row = {"measure": m, "fields": int(ok.sum())}
        for lvl, g in zip(config.FERT_RANK_ORDER, groups):
            row[f"n_{lvl}"] = len(g)
            row[f"median_{lvl}"] = g.median() if len(g) else np.nan
        row.update({"kruskal_H": kw[0], "kruskal_p": kw[1],
                    "spearman_rho": rho.statistic, "spearman_p": rho.pvalue})
        rows.append(row)
    return pd.DataFrame(rows)


def feature_matrix(fields: pd.DataFrame, merges: pd.DataFrame, feature_set: str = "core",
                   include_agzone: bool = False) -> pd.DataFrame:
    """Clustering features for each field-season (decisions D1-D3 applied).

    Columns: identifiers (``field_season_id``, ``season``, ``meg_env``, ``agzone``), then the
    features: ``alt_m`` (filled altitude), ``slope_pct``, merged categorical levels, and the
    ordered fertility rating as ``fert_rank`` (label) and ``fert_rank_code`` (0 = lowest).
    ``complete`` marks fields with every feature present. Expects ``fill_altitude`` output.
    """
    if "alt_feature" not in fields.columns:
        raise ValueError("Run fill_altitude() first")
    mapping = merge_map(merges)
    cats = [c for c in FEATURE_SETS[feature_set] if c in CATEGORICAL]
    out = fields[[config.FIELD_ID, "season", "meg_env", config.AGZONE]].copy()
    out["alt_m"] = fields["alt_feature"]
    out["alt_imputed"] = fields["alt_imputed"]
    out["slope_pct"] = fields["slope"]
    for c in cats:
        out[c] = fields[c].map(mapping.get(c, {})).where(fields[c].notna())
    present = set(out["fert_rank"].dropna())
    candidates = dict.fromkeys(config.FERT_RANK_ORDER + config.FERT_RANK_MERGED_ORDER)  # ordered, no duplicates
    order = sorted((lvl for lvl in candidates if lvl in present), key=_fert_position)
    out["fert_rank_code"] = out["fert_rank"].map({lvl: i for i, lvl in enumerate(order)})
    feature_cols = ["alt_m", "slope_pct"] + cats + ([config.AGZONE] if include_agzone else [])
    out["complete"] = out[feature_cols].notna().all(axis=1)
    return out


def _fert_position(level: str) -> float:
    """Position on the fertility scale; a merged level sits at the mean of its members."""
    base = {lvl: i for i, lvl in enumerate(config.FERT_RANK_ORDER)}
    if level in base:
        return base[level]
    members = config.CATEGORY_FAMILIES["fert_rank"][level]
    return float(np.mean([base[m] for m in members]))


# =========================================================================== phases 2-3: planned
def gower_distance(features: pd.DataFrame):
    """Gower distance matrix for mixed numeric and categorical features. Notebook 02."""
    raise NotImplementedError("Phase 2, notebook 02")


def fit_candidates(features: pd.DataFrame, k_range: tuple[int, int]) -> pd.DataFrame:
    """Fit k-prototypes, PAM on Gower distance and FAMD + HDBSCAN; return quality scores. Notebook 02."""
    raise NotImplementedError("Phase 2, notebook 02")


def bootstrap_stability(features: pd.DataFrame, method: str, k: int, n_boot: int) -> pd.DataFrame:
    """Jaccard similarity of each type across bootstrap resamples. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def season_holdout(fields: pd.DataFrame, method: str, k: int) -> pd.DataFrame:
    """Learn types on 21A + 22A, assign 22B fields, and compare with clustering all seasons. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def compare_with_labels(types: pd.Series, labels: pd.Series) -> dict:
    """Adjusted Rand index and cross-tabulation against mega-environment or agro-zone. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def profile_types(fields: pd.DataFrame, types: pd.Series) -> pd.DataFrame:
    """Plain-language profile of each type (size, typical altitude, soil, slope). Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")
