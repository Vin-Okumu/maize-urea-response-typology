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


# =========================================================================== phase 2: clustering
CLUSTER_NUMERIC = ["alt_m", "slope_pct", "fert_rank_code"]  # fertility is ordered, so numeric (Gower ranks it)
CLUSTER_CATEGORICAL = ["landscape_pos", "soil_color"]


def clustering_frame(features: pd.DataFrame, include_agzone: bool) -> pd.DataFrame:
    """The columns that are clustered, indexed by field. Numeric first, then categorical."""
    cats = CLUSTER_CATEGORICAL + ([config.AGZONE] if include_agzone else [])
    X = features.set_index(config.FIELD_ID)[CLUSTER_NUMERIC + cats].copy()
    X[CLUSTER_NUMERIC] = X[CLUSTER_NUMERIC].astype(float)
    X[cats] = X[cats].astype(str)
    if X.isna().any().any():
        raise ValueError("Clustering features must be complete; use the core feature table")
    return X


def categorical_columns(X: pd.DataFrame) -> list[str]:
    return [c for c in X.columns if c not in CLUSTER_NUMERIC]


def gower_distance(X: pd.DataFrame) -> np.ndarray:
    """Gower distance: each feature contributes equally; numeric differences are scaled by the
    feature's range, categorical features score 0 (same) or 1 (different)."""
    import gower

    cats = set(categorical_columns(X))
    D = gower.gower_matrix(X, cat_features=[c in cats for c in X.columns]).astype(float)
    D = (D + D.T) / 2  # remove float32 asymmetry
    np.fill_diagonal(D, 0.0)
    return D


def fit_pam(D: np.ndarray, k: int, seed: int = config.RANDOM_STATE) -> dict:
    """k-medoids (FasterPAM) on a precomputed distance matrix. Medoids are real fields."""
    import kmedoids

    res = kmedoids.fasterpam(D, k, init="build", random_state=seed)
    return {"labels": np.asarray(res.labels), "medoids": np.asarray(res.medoids), "loss": float(res.loss)}


def fit_kprototypes(X: pd.DataFrame, k: int, seed: int = config.RANDOM_STATE) -> dict:
    """k-prototypes on standardised numeric features and raw categorical features."""
    from kmodes.kprototypes import KPrototypes

    Z = X.copy()
    num = [c for c in X.columns if c in CLUSTER_NUMERIC]
    mean, std = Z[num].mean(), Z[num].std().replace(0, 1)  # a constant feature stays at 0, not NaN
    Z[num] = (Z[num] - mean) / std
    cat_idx = [X.columns.get_loc(c) for c in categorical_columns(X)]
    model = KPrototypes(n_clusters=k, init="Cao", n_init=config.KPROTO_N_INIT, random_state=seed)
    labels = model.fit_predict(Z.to_numpy(dtype=object), categorical=cat_idx)
    return {"labels": np.asarray(labels), "cost": float(model.cost_), "gamma": float(model.gamma),
            "model": model, "mean": mean, "std": std, "cat_idx": cat_idx}


def predict_kprototypes(fit: dict, X_new: pd.DataFrame) -> np.ndarray:
    """Assign new fields to the nearest prototype, scaled with the training fields' mean and SD."""
    Z = X_new.copy()
    num = list(fit["mean"].index)
    Z[num] = (Z[num] - fit["mean"]) / fit["std"]
    return np.asarray(fit["model"].predict(Z.to_numpy(dtype=object), categorical=fit["cat_idx"]))


def famd_coordinates(X: pd.DataFrame, inertia: float = config.FAMD_INERTIA) -> tuple[pd.DataFrame, pd.DataFrame]:
    """FAMD row coordinates, keeping components until `inertia` of the total is explained.

    Returns (coordinates, summary of every component's share of inertia).
    """
    import prince

    n_levels = sum(X[c].nunique() for c in categorical_columns(X))
    max_comp = len([c for c in X.columns if c in CLUSTER_NUMERIC]) + n_levels - len(categorical_columns(X))
    famd = prince.FAMD(n_components=max_comp, random_state=config.RANDOM_STATE)
    famd.fit(X)
    share = np.asarray(famd.percentage_of_variance_) / 100
    summary = pd.DataFrame({"component": range(1, len(share) + 1), "share": share,
                            "cumulative": np.cumsum(share)})
    keep = int(np.searchsorted(summary["cumulative"].to_numpy(), inertia - 1e-9) + 1)
    summary["kept"] = summary["component"] <= keep
    coords = famd.row_coordinates(X).iloc[:, :keep]
    coords.columns = [f"F{i + 1}" for i in range(keep)]
    return coords, summary


def fit_hdbscan(coords: pd.DataFrame, min_cluster_size: int = config.MIN_TYPE_SIZE) -> dict:
    """HDBSCAN on FAMD coordinates. Label -1 = noise (no type)."""
    from sklearn.cluster import HDBSCAN

    labels = HDBSCAN(min_cluster_size=min_cluster_size, copy=True).fit_predict(coords.to_numpy())
    return {"labels": np.asarray(labels)}


def score_labels(D: np.ndarray, labels: np.ndarray) -> dict:
    """Common yardstick for every candidate: silhouette on the Gower distance (noise excluded),
    number of types, smallest type and share of fields left as noise."""
    from sklearn.metrics import silhouette_score

    labels = np.asarray(labels)
    assigned = labels >= 0
    types = np.unique(labels[assigned])
    sizes = pd.Series(labels[assigned]).value_counts()
    sil = (silhouette_score(D[np.ix_(assigned, assigned)], labels[assigned], metric="precomputed")
           if len(types) > 1 else np.nan)
    return {"n_types": len(types), "silhouette": float(sil), "min_type_size": int(sizes.min()) if len(sizes) else 0,
            "noise_share": float(1 - assigned.mean()),
            "type_sizes": "/".join(str(int(s)) for s in sorted(sizes, reverse=True))}


def _reference_sample(X: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """One gap-statistic reference dataset: features drawn independently (numeric uniform over
    the observed range, categorical from the observed level frequencies), so it has no structure."""
    ref = {}
    for c in X.columns:
        if c in CLUSTER_NUMERIC:
            ref[c] = rng.uniform(X[c].min(), X[c].max(), len(X))
        else:
            freq = X[c].value_counts(normalize=True)
            ref[c] = rng.choice(freq.index.to_numpy(), size=len(X), p=freq.to_numpy())
    return pd.DataFrame(ref, columns=X.columns)


def gap_statistic(X: pd.DataFrame, D: np.ndarray, k_values, n_refs: int = config.GAP_REFERENCES,
                  seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """Gap statistic for PAM (Tibshirani et al. 2001): how much tighter the real types are than
    types found in structureless reference data. W = total distance of fields to their medoid."""
    rng = np.random.default_rng(seed)
    refs = [gower_distance(_reference_sample(X, rng)) for _ in range(n_refs)]
    rows = []
    for k in k_values:
        log_w = np.log(fit_pam(D, k)["loss"])
        ref_log_w = np.array([np.log(fit_pam(R, k)["loss"]) for R in refs])
        rows.append({"k": k, "log_W": log_w, "gap": ref_log_w.mean() - log_w,
                     "gap_se": ref_log_w.std(ddof=1) * np.sqrt(1 + 1 / n_refs)})
    out = pd.DataFrame(rows)
    nxt = out["gap"].shift(-1) - out["gap_se"].shift(-1)
    out["tibshirani_ok"] = out["gap"] >= nxt  # smallest k where this holds is Tibshirani's choice
    return out


def fit_candidates(X: pd.DataFrame, D: np.ndarray, coords: pd.DataFrame,
                   k_values=config.K_SEARCH) -> tuple[pd.DataFrame, dict]:
    """Fit PAM and k-prototypes for each k, and HDBSCAN once; score all on the Gower distance.

    Returns (candidate table, {candidate id: labels}).
    """
    rows, labels = [], {}
    for method, fit in (("PAM", lambda k: fit_pam(D, k)), ("k-prototypes", lambda k: fit_kprototypes(X, k))):
        for k in k_values:
            row, lab = candidate_row(method, k, fit(k), D)
            rows.append(row)
            labels[row["candidate"]] = lab
    row, lab = candidate_row("FAMD+HDBSCAN", None, fit_hdbscan(coords), D)
    rows.append(row)
    labels[row["candidate"]] = lab
    return add_agreement(pd.DataFrame(rows), labels), labels


def candidate_row(method: str, k: int | None, result: dict, D: np.ndarray) -> tuple[dict, np.ndarray]:
    """One row of the candidate table: id, method, k, the method's own objective, and the common scores."""
    s = score_labels(D, result["labels"])
    k = s["n_types"] if k is None else k
    objective = result.get("loss", result.get("cost", np.nan))
    row = {"candidate": f"{method} k={k}", "method": method, "k": k, "objective": objective, **s}
    return row, result["labels"]


def add_agreement(table: pd.DataFrame, labels: dict) -> pd.DataFrame:
    """Best ARI between each candidate and another method's candidate with the same k."""
    from sklearn.metrics import adjusted_rand_score

    def best(row):
        others = table[(table["k"] == row["k"]) & (table["method"] != row["method"])]
        aris = [adjusted_rand_score(labels[row["candidate"]], labels[o]) for o in others["candidate"]]
        return max(aris) if aris else np.nan

    out = table.copy()
    out["best_ari_other_method"] = out.apply(best, axis=1)
    return out


def gower_contributions(X: pd.DataFrame) -> pd.DataFrame:
    """Average dissimilarity each feature adds to the Gower distance between two fields.

    Gower is the mean of these per-feature terms, so a feature with a larger average term pulls
    the distance, and the clustering, more. Categorical terms are 0/1 mismatches; numeric terms
    are absolute differences divided by the feature's range.
    """
    iu = np.triu_indices(len(X), 1)
    rows = []
    for c in X.columns:
        v = X[c].to_numpy()
        if c in CLUSTER_NUMERIC:
            span = v.max() - v.min()
            d = np.abs(v[:, None] - v[None, :]) / (span if span else 1)
        else:
            d = (v[:, None] != v[None, :]).astype(float)
        rows.append({"feature": c, "kind": "numeric" if c in CLUSTER_NUMERIC else "categorical",
                     "mean_dissimilarity": float(d[iu].mean())})
    out = pd.DataFrame(rows)
    out["share_of_distance"] = out["mean_dissimilarity"] / out["mean_dissimilarity"].sum()
    return out.sort_values("share_of_distance", ascending=False, ignore_index=True)


def shortlist(candidates: pd.DataFrame) -> pd.DataFrame:
    """Pre-set rule: eligible if k in 3-6, every type >= 30 fields and noise <= 10%; candidates two
    methods agree on (ARI >= 0.6) rank first, then by silhouette; keep up to 3."""
    lo, hi = config.N_TYPES_RANGE
    c = candidates.copy()
    c["eligible"] = (c["k"].between(lo, hi) & (c["min_type_size"] >= config.MIN_TYPE_SIZE)
                     & (c["noise_share"] <= config.MAX_NOISE_SHARE))
    c["agreed"] = c["best_ari_other_method"] >= config.AGREEMENT_ARI
    ranked = c[c["eligible"]].sort_values(["agreed", "silhouette"], ascending=[False, False])
    c["shortlisted"] = c["candidate"].isin(ranked["candidate"].head(config.SHORTLIST_SIZE))
    c["rank"] = c["candidate"].map({cid: i + 1 for i, cid in enumerate(ranked["candidate"])})
    return c


def refit(method: str, k: int, X: pd.DataFrame, D: np.ndarray) -> np.ndarray:
    """Labels for one method and k on a given feature frame (used for the without-agro-zone run)."""
    if method == "PAM":
        return fit_pam(D, k)["labels"]
    if method == "k-prototypes":
        return fit_kprototypes(X, k)["labels"]
    if method == "FAMD+HDBSCAN":
        coords, _ = famd_coordinates(X)
        return fit_hdbscan(coords)["labels"]
    raise ValueError(method)


def profile_table(X: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """First profile of each type: size, median altitude and slope, share rated high fertility,
    and the most common level of each categorical feature (with its share)."""
    df = X.copy()
    df["type"] = labels
    if pd.api.types.is_numeric_dtype(df["type"]):
        df = df[df["type"] >= 0]  # -1 = HDBSCAN noise
    rows = []
    for t, g in df.groupby("type"):
        row = {"type": t, "fields": len(g), "median_alt_m": g["alt_m"].median(),
               "alt_min_m": g["alt_m"].min(), "alt_max_m": g["alt_m"].max(),
               "median_slope_pct": g["slope_pct"].median(), "share_high_fertility": (g["fert_rank_code"] > 0).mean()}
        for c in categorical_columns(X):
            top = g[c].value_counts(normalize=True)
            row[c] = f"{top.index[0]} ({top.iloc[0]:.0%})"
        rows.append(row)
    return pd.DataFrame(rows)


# =========================================================================== phase 3: validation
def _fit_labels(method: str, k: int, X: pd.DataFrame, D: np.ndarray) -> np.ndarray:
    if method == "PAM":
        return fit_pam(D, k)["labels"]
    if method == "k-prototypes":
        return fit_kprototypes(X, k)["labels"]
    raise ValueError(f"Stability is defined for PAM and k-prototypes, not {method}")


def bootstrap_stability(X: pd.DataFrame, D: np.ndarray, method: str, k: int, labels: np.ndarray,
                        n_boot: int = config.N_BOOTSTRAP, seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """Clusterwise Jaccard stability (Hennig 2007, as in R's fpc::clusterboot).

    Each bootstrap resample draws the fields with replacement and refits the method. For every
    original type, the Jaccard similarity with its best-matching type in the refit is computed
    over the fields that were drawn. Returns one row per original type with the mean Jaccard and
    the share of resamples in which the type dissolved (best Jaccard below 0.5).
    """
    rng = np.random.default_rng(seed)
    labels = np.asarray(labels)
    types = np.unique(labels)
    jac = np.full((n_boot, len(types)), np.nan)
    for b in range(n_boot):
        idx = rng.choice(len(labels), size=len(labels), replace=True)
        boot = _fit_labels(method, k, X.iloc[idx], D[np.ix_(idx, idx)])
        # one label per drawn field (first occurrence)
        uniq, first = np.unique(idx, return_index=True)
        boot_of = boot[first]
        orig_of = labels[uniq]
        for j, t in enumerate(types):
            in_t = orig_of == t
            if not in_t.any():
                continue
            best = 0.0
            for u in np.unique(boot_of):
                in_u = boot_of == u
                best = max(best, (in_t & in_u).sum() / (in_t | in_u).sum())
            jac[b, j] = best
    return pd.DataFrame({
        "type": types, "fields": [int((labels == t).sum()) for t in types],
        "mean_jaccard": np.nanmean(jac, axis=0),
        "share_dissolved": np.nanmean(jac < 0.5, axis=0),
    })


def stability_band(jaccard: float) -> str:
    """Hennig's interpretation, with the charter's target (0.75) and gate (0.60)."""
    if jaccard >= config.STABILITY_TARGET_JACCARD:
        return "stable"
    if jaccard >= config.STABILITY_GATE_JACCARD:
        return "weak pattern"
    return "not stable"


def season_holdout(X: pd.DataFrame, D: np.ndarray, seasons: pd.Series, method: str, k: int,
                   labels: np.ndarray, holdout: str) -> dict:
    """Fit on the other seasons, assign the held-out season's fields to the nearest medoid
    (PAM, on the full Gower distance) or prototype (k-prototypes), and compare with the types
    those fields get when all seasons are clustered together (ARI)."""
    from sklearn.metrics import adjusted_rand_score

    test = (seasons == holdout).to_numpy()
    train_idx, test_idx = np.flatnonzero(~test), np.flatnonzero(test)
    if method == "PAM":
        fit = fit_pam(D[np.ix_(train_idx, train_idx)], k)
        medoids = train_idx[fit["medoids"]]
        assigned = np.argmin(D[np.ix_(test_idx, medoids)], axis=1)
    elif method == "k-prototypes":
        fit = fit_kprototypes(X.iloc[train_idx], k)
        assigned = predict_kprototypes(fit, X.iloc[test_idx])
    else:
        raise ValueError(method)
    full = np.asarray(labels)[test_idx]
    return {"holdout_season": holdout, "train_fields": len(train_idx), "test_fields": len(test_idx),
            "ari_holdout_vs_full": float(adjusted_rand_score(full, assigned))}


def compare_with_labels(D: np.ndarray, groupings: dict[str, np.ndarray], references: dict[str, np.ndarray]) -> pd.DataFrame:
    """Each grouping on the common yardstick (silhouette on the Gower distance, size of the
    smallest group) and its agreement (ARI) with each reference grouping."""
    from sklearn.metrics import adjusted_rand_score

    rows = []
    for name, lab in groupings.items():
        lab = np.asarray(lab)
        s = score_labels(D, pd.factorize(lab)[0])
        row = {"grouping": name, "groups": s["n_types"], "silhouette": s["silhouette"],
               "smallest_group": s["min_type_size"]}
        for ref, ref_lab in references.items():
            row[f"ARI vs {ref}"] = float(adjusted_rand_score(ref_lab, lab))
        rows.append(row)
    return pd.DataFrame(rows)


def gate_decision(candidates: pd.DataFrame, ari_with_agzone: dict[str, float]) -> dict:
    """Phase 3 gate, with the rules fixed before notebook 03 was run.

    ``candidates``: one row per candidate with ``candidate``, ``weakest_jaccard``,
    ``holdout_ari_22B`` and ``silhouette``. A candidate passes if its weakest type has mean
    Jaccard >= 0.60 and its 22B hold-out ARI >= 0.6. The best passing candidate (weakest-type
    Jaccard, then silhouette) wins, unless its ARI with agro-zone is >= 0.6, in which case
    agro-zone goes forward instead. If nothing passes, notebook 04 uses the existing groupings.
    """
    c = candidates.copy()
    c["passes_stability"] = c["weakest_jaccard"] >= config.STABILITY_GATE_JACCARD
    c["passes_holdout"] = c["holdout_ari_22B"] >= config.AGREEMENT_ARI
    c["passes_gate"] = c["passes_stability"] & c["passes_holdout"]
    passing = c[c["passes_gate"]].sort_values(["weakest_jaccard", "silhouette"], ascending=False)
    decision = {"candidates": c.to_dict("records"), "winner": None, "winner_ari_with_agzone": None}
    if passing.empty:
        decision.update(outcome="no candidate passes", forward="mega-environment and agro-zone",
                        typology_adds_value=False)
        return decision
    winner = passing.iloc[0]["candidate"]
    ari = ari_with_agzone[winner]
    decision.update(winner=winner, winner_ari_with_agzone=ari)
    if ari >= config.AGREEMENT_ARI:
        decision.update(outcome="winner is agro-zone in disguise", forward="agro-zone",
                        typology_adds_value=False)
    else:
        decision.update(outcome="typology passes", forward=winner, typology_adds_value=True)
    return decision


def validate_shortlist(X: pd.DataFrame, D: np.ndarray, shortlist: list[dict], labels: dict,
                       seasons: pd.Series, agzone: np.ndarray, meg_env: np.ndarray,
                       n_boot: int = config.N_BOOTSTRAP) -> dict:
    """Notebook 03 in one call (used by the pipeline): stability, season hold-out, comparison with
    the existing groupings, and the gate decision."""
    order = [c["candidate"] for c in shortlist]
    stab = []
    for c in shortlist:
        st = bootstrap_stability(X, D, c["method"], c["k"], labels[c["candidate"]], n_boot=n_boot)
        st.insert(0, "candidate", c["candidate"])
        st["band"] = st["mean_jaccard"].map(stability_band)
        stab.append(st)
    stability = pd.concat(stab, ignore_index=True)
    holdout = pd.DataFrame([{"candidate": c["candidate"],
                             **season_holdout(X, D, seasons, c["method"], c["k"], labels[c["candidate"]], s),
                             "gated": s == "22B"}
                            for c in shortlist for s in config.SEASONS])
    refs = {"agro-zone": np.asarray(agzone), "mega-environment": np.asarray(meg_env)}
    comparison = compare_with_labels(D, {**{cid: labels[cid] for cid in order}, **refs}, refs)
    summary = pd.DataFrame({
        "candidate": order,
        "weakest_jaccard": stability.groupby("candidate")["mean_jaccard"].min().loc[order].to_numpy(),
        "holdout_ari_22B": holdout[holdout["gated"]].set_index("candidate").loc[order, "ari_holdout_vs_full"].to_numpy(),
        "silhouette": comparison.set_index("grouping").loc[order, "silhouette"].to_numpy(),
    })
    gate = gate_decision(summary, comparison.set_index("grouping")["ARI vs agro-zone"].to_dict())
    return {"stability": stability, "holdout": holdout, "comparison": comparison, "gate": gate}


def describe_groups(profiles: pd.DataFrame) -> pd.Series:
    """One plain-language sentence per group from ``profile_table`` output."""
    readable = {"red_less": "red (less intense)", "red_more": "red (more intense)", "black": "black",
                "brown_grey_yellow": "brown, grey or yellow", "hills_terraces": "hills or terraces",
                "Valley": "valley floors"}

    def top(cell):
        level, share = str(cell).rsplit(" (", 1)
        return readable.get(level, level.replace("_", " ")), share.rstrip(")")

    out = []
    for _, r in profiles.iterrows():
        soil, soil_share = top(r["soil_color"])
        land, land_share = top(r["landscape_pos"])
        fert = r["share_high_fertility"]
        fert_text = ("all rated high fertility by the farmer" if fert == 1 else
                     "none rated high fertility by the farmer" if fert == 0 else
                     f"{fert:.0%} rated high fertility by the farmer")
        out.append(
            f"{r['fields']} fields, {fert_text}; altitude {r['alt_min_m']:,.0f}–{r['alt_max_m']:,.0f} m "
            f"(median {r['median_alt_m']:,.0f} m), median slope {r['median_slope_pct']:.0f}%; "
            f"mostly {soil} soils ({soil_share}) on {land} ({land_share})."
        )
    return pd.Series(out, index=profiles.index, name="description")
