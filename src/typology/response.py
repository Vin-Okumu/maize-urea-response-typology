"""Objective 2: Urea response by field type and by field (notebooks 04-05, charter phases 4-5).

Phase 4 (notebook 04) is built: mixed models with a grouping x treatment interaction, gains by
group, comparison of groupings, and a model-free cross-check. Phase 5 functions are planned.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy import stats

from . import config, data

TREATMENT_CODES = ["A", "B", "C", "D"]        # A = 50 kg/ha at V6, the baseline
COMPARISONS = [("B", "A"), ("C", "A"), ("D", "A"), ("D", "C")]
GROUPINGS = {"field_type": "field type", "meg_env": "mega-environment", "agzone": "agro-zone"}


# =========================================================================== phase 4: response by group
def response_frame(combined: pd.DataFrame, typology: pd.DataFrame) -> pd.DataFrame:
    """One row per plot with a yield: treatment code, season, field id, the three groupings and
    the implausible-yield flag. The field type is stored as text (``type 0``, ...)."""
    plots = data.trial_plots(combined)
    plots = plots[plots["yield_tha"].notna() & plots["urea_rate_timing"].isin(config.TREATMENTS)]
    df = plots[[config.FIELD_ID, "plot_id", "season", "urea_rate_timing", "yield_tha",
                "flag_implausible_yield"]].copy()
    df["treat"] = pd.Categorical(df["urea_rate_timing"].map(config.TREATMENT_CODES), categories=TREATMENT_CODES)
    typ = typology.set_index(config.FIELD_ID)
    df = df.join(typ[["meg_env", config.AGZONE, "field_type"]], on=config.FIELD_ID, validate="many_to_one")
    df["field_type"] = df["field_type"].map(lambda t: f"type {int(t)}" if pd.notna(t) else np.nan)
    df["flag_implausible_yield"] = df["flag_implausible_yield"].astype(bool)
    return df.dropna(subset=["field_type", "meg_env", config.AGZONE]).reset_index(drop=True)


def fit_mixed(df: pd.DataFrame, formula: str):
    """Linear mixed model with a random intercept per field, fitted by maximum likelihood
    (needed for likelihood-ratio tests and AIC). Default optimiser, as in project 1."""
    import statsmodels.formula.api as smf

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # convergence chatter; convergence is checked below
        res = smf.mixedlm(formula, df, groups=df[config.FIELD_ID]).fit(reml=False)
    if not res.converged:
        raise RuntimeError(f"Mixed model did not converge: {formula}")
    return res


def lr_test(full, reduced) -> dict:
    """Likelihood-ratio test of nested ML fits; df = difference in fixed-effect parameters."""
    stat = 2 * (full.llf - reduced.llf)
    df = len(full.fe_params) - len(reduced.fe_params)
    return {"lr_statistic": float(stat), "df": int(df), "p_value": float(stats.chi2.sf(stat, df))}


def _formulas(group: str) -> tuple[str, str]:
    """(interaction model, additive model) for a grouping, with season as a fixed effect."""
    g = f"C({group})"
    return (f"yield_tha ~ C(treat) * {g} + C(season)", f"yield_tha ~ C(treat) + {g} + C(season)")


def interaction_test(df: pd.DataFrame, group: str) -> dict:
    """Does the response to Urea differ between the groups? LR test of grouping x treatment.

    Also returns the AIC and BIC of both models. The *gain* from the interaction
    (additive-model AIC minus interaction-model AIC) measures what letting the response differ by
    group is worth after paying for its extra parameters; positive = worth it. Whole-model AIC
    is reported too, but it mostly reflects how well a grouping explains yield *level*.
    """
    full_f, red_f = _formulas(group)
    full, red = fit_mixed(df, full_f), fit_mixed(df, red_f)
    return {"grouping": GROUPINGS.get(group, group), "column": group, "groups": int(df[group].nunique()),
            **lr_test(full, red),
            "aic_gain_from_interaction": float(red.aic - full.aic),
            "bic_gain_from_interaction": float(red.bic - full.bic),
            "aic_interaction_model": float(full.aic), "bic_interaction_model": float(full.bic),
            "n_plots": int(full.nobs), "n_fields": int(df[config.FIELD_ID].nunique())}


def compare_groupings(df: pd.DataFrame, groups=tuple(GROUPINGS)) -> pd.DataFrame:
    """Interaction test for each grouping.

    Rule: a grouping explains differences in response better than another only if its AIC gain
    from the interaction is at least 2 larger (Burnham & Anderson), and a gain below 2 means the
    interaction is not worth its parameters. BIC gains are reported alongside as a stricter check.
    """
    out = pd.DataFrame([interaction_test(df, g) for g in groups])
    out["interaction_worth_it_aic"] = out["aic_gain_from_interaction"] >= 2
    out["rank_by_aic_gain"] = out["aic_gain_from_interaction"].rank(ascending=False, method="min").astype(int)
    return out


def added_beyond(df: pd.DataFrame, base: str = "meg_env", extra: str = "field_type") -> dict:
    """Does extra x treatment improve on base x treatment? Nested LR test."""
    full = fit_mixed(df, f"yield_tha ~ C(treat) * C({base}) + C(treat) * C({extra}) + C(season)")
    red = fit_mixed(df, f"yield_tha ~ C(treat) * C({base}) + C({extra}) + C(season)")
    return {"base": GROUPINGS.get(base, base), "added": f"{GROUPINGS.get(extra, extra)} x treatment",
            **lr_test(full, red)}


def gains_by_group(df: pd.DataFrame, group: str) -> pd.DataFrame:
    """Gain of B, C, D over A, and D over C, within each group, with 95% CIs.

    Uses a cell-means parametrisation (one mean per group x treatment cell, plus season), which
    fits the same model as the interaction model, so each gain is a simple contrast of two cells.
    Holm correction is applied across all comparisons in the table.
    """
    from statsmodels.stats.multitest import multipletests

    cells = df.assign(cell=df[group].astype(str) + "|" + df["treat"].astype(str))
    res = fit_mixed(cells, "yield_tha ~ 0 + C(cell) + C(season)")  # one coefficient per cell
    names = list(res.fe_params.index)  # t_test takes contrasts over the fixed effects only
    rows = []
    for g in sorted(df[group].unique()):
        n_fields = df.loc[df[group] == g, config.FIELD_ID].nunique()
        for a, b in COMPARISONS:
            L = np.zeros(len(names))
            L[names.index(f"C(cell)[{g}|{a}]")] = 1
            L[names.index(f"C(cell)[{g}|{b}]")] = -1
            t = res.t_test(L[None, :])
            lo, hi = np.asarray(t.conf_int()).ravel()
            rows.append({"group": g, "fields": int(n_fields), "comparison": f"{a} vs {b}",
                         "gain_tha": float(np.asarray(t.effect).ravel()[0]),
                         "se": float(np.asarray(t.sd).ravel()[0]), "ci_low": lo, "ci_high": hi,
                         "p_value": float(np.asarray(t.pvalue).ravel()[0])})
    out = pd.DataFrame(rows)
    out["p_holm"] = multipletests(out["p_value"], method="holm")[1]
    out["significant_holm"] = out["p_holm"] < 0.05
    return out


def paired_gains(response: pd.DataFrame, typology: pd.DataFrame, group: str = "field_type") -> pd.DataFrame:
    """Model-free cross-check: mean within-field gain per group with a t-based 95% CI."""
    df = response.merge(typology[[config.FIELD_ID, group]], on=config.FIELD_ID)
    if group == "field_type":
        df[group] = df[group].map(lambda t: f"type {int(t)}")
    rows = []
    for g, sub in df.groupby(group):
        for code in "BCD":
            x = sub[f"gain_{code}_vs_A"].dropna()
            half = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
            rows.append({"group": g, "comparison": f"{code} vs A", "fields": len(x), "mean_gain_tha": x.mean(),
                         "ci_low": x.mean() - half, "ci_high": x.mean() + half})
    return pd.DataFrame(rows)


def variance_share(res) -> float:
    """Share of the residual-plus-field variance that lies between fields (intraclass correlation)."""
    between = float(res.cov_re.iloc[0, 0])
    return between / (between + float(res.scale))


# =========================================================================== phase 5: response by field
SIM_TARGET_TYPE = "type 2"     # smallest type, so the hardest case for detection
SIM_TREATMENT = "D"
POWER_DELTAS = (0.0, 0.25, 0.5, 0.75, 1.0)
POWER_REPS = 100
POWER_TARGET = 0.80
CATE_FOLDS = 5
CATE_FEATURES_NUMERIC = ["alt_m", "slope_pct", "fert_rank_code"]
CATE_FEATURES_CATEGORICAL = ["landscape_pos", "soil_color", config.AGZONE, "meg_env", "season"]


def inject_known_response(df: pd.DataFrame, delta: float, target_type: str = SIM_TARGET_TYPE,
                          treatment: str = SIM_TREATMENT) -> pd.DataFrame:
    """Copy of the plot data with ``delta`` t/ha added to every ``treatment`` plot in
    ``target_type``. All other plots, and so the real noise, are unchanged."""
    out = df.copy()
    hit = (out["field_type"] == target_type) & (out["treat"].astype(str) == treatment)
    out.loc[hit, "yield_tha"] = out.loc[hit, "yield_tha"] + delta
    return out


def cluster_bootstrap(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Resample whole fields with replacement; a field drawn twice becomes two fields.

    Not used for power: notebook 05 showed it gives a 37% false-positive rate at delta = 0
    (duplicated fields look independent, and resamples keep the sample's own chance
    differences between types). Kept so that rejected run can be reproduced."""
    fields = df[config.FIELD_ID].unique()
    draw = rng.choice(fields, size=len(fields), replace=True)
    by_field = {f: g for f, g in df.groupby(config.FIELD_ID)}
    parts = [by_field[f].assign(**{config.FIELD_ID: f"{f}#{i}"}) for i, f in enumerate(draw)]
    return pd.concat(parts, ignore_index=True)


def shuffle_field_types(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Shuffle the field-type labels across fields (type sizes unchanged). Any real link between
    type and response is broken, so 'no difference between types' is true by construction,
    while every real yield and its noise is kept."""
    types = df.groupby(config.FIELD_ID)["field_type"].first()
    shuffled = pd.Series(rng.permutation(types.to_numpy()), index=types.index)
    return df.assign(field_type=df[config.FIELD_ID].map(shuffled))


def power_simulation(df: pd.DataFrame, deltas=POWER_DELTAS, n_reps: int = POWER_REPS,
                     seed: int = config.RANDOM_STATE, progress=None) -> pd.DataFrame:
    """Power of notebook 04's main test (field type x treatment) to detect an injected extra
    gain of ``delta`` for D in the target type. Each repetition shuffles the field-type labels
    (so the null holds exactly), then injects every delta into the same shuffle (common random
    numbers, so the curve is smooth). At delta = 0 the detection rate is the false-positive rate."""
    rng = np.random.default_rng(seed)
    rows = []
    for r in range(n_reps):
        shuffled = shuffle_field_types(df, rng)
        for d in deltas:
            p = interaction_test(inject_known_response(shuffled, d), "field_type")["p_value"]
            rows.append({"rep": r, "delta": d, "p_value": p})
        if progress:
            progress(r)
    return pd.DataFrame(rows)


def power_summary(sims: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Share of repetitions detecting the difference (p < alpha) at each delta, with a 95%
    Wilson interval."""
    from statsmodels.stats.proportion import proportion_confint

    out = sims.assign(detected=sims["p_value"] < alpha).groupby("delta")["detected"].agg(["sum", "count"])
    lo, hi = proportion_confint(out["sum"], out["count"], method="wilson")
    return pd.DataFrame({"delta": out.index, "power": out["sum"] / out["count"], "ci_low": lo, "ci_high": hi,
                         "reps": out["count"]}).reset_index(drop=True)


def minimum_detectable(power: pd.DataFrame, target: float = POWER_TARGET) -> float | None:
    """Smallest delta reaching the target power, by linear interpolation; None if never reached."""
    p = power.sort_values("delta")
    above = p[p["power"] >= target]
    if above.empty:
        return None
    i = above.index[0]
    if i == p.index[0]:
        return float(p.loc[i, "delta"])
    prev = p.loc[:i].iloc[-2]
    cur = p.loc[i]
    return float(prev["delta"] + (target - prev["power"]) * (cur["delta"] - prev["delta"]) / (cur["power"] - prev["power"]))


def cate_design(features: pd.DataFrame) -> pd.DataFrame:
    """Field-level covariates for the causal forest (numeric + one-hot categorical), indexed by field."""
    f = features.set_index(config.FIELD_ID)
    return pd.get_dummies(f[CATE_FEATURES_NUMERIC + CATE_FEATURES_CATEGORICAL], dtype=float)


def _causal_forest(seed: int):
    from econml.dml import CausalForestDML
    from sklearn.dummy import DummyClassifier
    from sklearn.ensemble import RandomForestRegressor

    # Treatment is randomised within fields (half A, half D), so the propensity model is the known 0.5
    return CausalForestDML(model_y=RandomForestRegressor(n_estimators=200, min_samples_leaf=5, random_state=seed),
                           model_t=DummyClassifier(strategy="prior"), discrete_treatment=True, cv=5,
                           n_estimators=1000, min_samples_leaf=10, random_state=seed)


def fit_causal_forest(df: pd.DataFrame, Xf: pd.DataFrame, seed: int = config.RANDOM_STATE):
    """Causal forest for the gain of D over A, on the A and D plots, nuisance models cross-fitted
    by field."""
    ad = df[df["treat"].astype(str).isin(["A", "D"])]
    est = _causal_forest(seed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        est.fit(ad["yield_tha"].to_numpy(), (ad["treat"].astype(str) == "D").astype(int).to_numpy(),
                X=Xf.loc[ad[config.FIELD_ID]].to_numpy(), groups=ad[config.FIELD_ID].to_numpy())
    return est


def cross_fitted_cate(df: pd.DataFrame, Xf: pd.DataFrame, folds: int = CATE_FOLDS,
                      seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """Out-of-sample predicted gain (D - A) for every field: whole fields are held out in each fold,
    so no field's prediction comes from a model that saw it."""
    from sklearn.model_selection import KFold

    fields = np.array(sorted(df[config.FIELD_ID].unique()))
    rows = []
    for k, (tr, te) in enumerate(KFold(folds, shuffle=True, random_state=seed).split(fields)):
        est = fit_causal_forest(df[df[config.FIELD_ID].isin(fields[tr])], Xf, seed)
        rows.append(pd.DataFrame({config.FIELD_ID: fields[te], "fold": k,
                                  "cate": est.effect(Xf.loc[fields[te]].to_numpy()).ravel()}))
    return pd.concat(rows, ignore_index=True)


def observed_gains(df: pd.DataFrame) -> pd.Series:
    """Each field's observed D - A difference (one plot each), the unbiased but noisy truth."""
    wide = df.pivot_table(index=config.FIELD_ID, columns="treat", values="yield_tha", observed=True)
    return (wide["D"] - wide["A"]).dropna().rename("observed_gain")


def blp_test(cate: pd.DataFrame, observed: pd.Series) -> dict:
    """Calibration test (best linear predictor, Chernozhukov et al.): regress observed gains on the
    mean prediction and the prediction's deviation from it. A slope on the deviation clearly above 0
    means the model has found real differences between fields. Robust (HC3) standard errors."""
    import statsmodels.api as sm

    d = cate.set_index(config.FIELD_ID).join(observed, how="inner")
    dev = d["cate"] - d["cate"].mean()
    fit = sm.OLS(d["observed_gain"], sm.add_constant(dev.rename("cate_deviation"))).fit(cov_type="HC3")
    slope, p_two = fit.params["cate_deviation"], fit.pvalues["cate_deviation"]
    lo, hi = fit.conf_int().loc["cate_deviation"]
    return {"fields": len(d), "mean_gain": float(fit.params["const"]), "slope": float(slope),
            "slope_ci_low": float(lo), "slope_ci_high": float(hi), "slope_p": float(p_two),
            "cate_sd": float(d["cate"].std())}


def gates(cate: pd.DataFrame, observed: pd.Series, groups: int = 3) -> tuple[pd.DataFrame, dict]:
    """Group average gains: fields split into equal groups by predicted gain; mean *observed* gain
    in each with a t interval, and the top-minus-bottom difference (Welch)."""
    d = cate.set_index(config.FIELD_ID).join(observed, how="inner")
    d["group"] = pd.qcut(d["cate"].rank(method="first"), groups, labels=[f"G{i + 1}" for i in range(groups)])
    rows = []
    for g, sub in d.groupby("group", observed=True):
        x = sub["observed_gain"]
        half = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
        rows.append({"group": g, "fields": len(x), "mean_predicted": sub["cate"].mean(),
                     "mean_observed": x.mean(), "ci_low": x.mean() - half, "ci_high": x.mean() + half})
    top, bottom = d.loc[d["group"] == f"G{groups}", "observed_gain"], d.loc[d["group"] == "G1", "observed_gain"]
    diff = top.mean() - bottom.mean()
    se = np.sqrt(top.var(ddof=1) / len(top) + bottom.var(ddof=1) / len(bottom))
    dof = se**4 / ((top.var(ddof=1) / len(top)) ** 2 / (len(top) - 1) + (bottom.var(ddof=1) / len(bottom)) ** 2 / (len(bottom) - 1))
    half = stats.t.ppf(0.975, dof) * se
    return pd.DataFrame(rows), {"top_minus_bottom": float(diff), "ci_low": float(diff - half),
                                "ci_high": float(diff + half), "p_value": float(2 * stats.t.sf(abs(diff / se), dof))}


def heterogeneity_verdict(blp: dict, gates_diff: dict) -> bool:
    """Pre-set rule: real differences between fields only if the calibration slope is > 0 with
    p < 0.05 AND the top-vs-bottom group difference's 95% CI excludes 0."""
    return bool(blp["slope"] > 0 and blp["slope_p"] < 0.05 and gates_diff["ci_low"] > 0)


def qini_curve(cate: pd.DataFrame, observed: pd.Series) -> tuple[pd.DataFrame, float]:
    """Cumulative observed gain when fields are taken in order of predicted gain, against taking
    them at random. Returns the curve and the area between the two, scaled by the number of fields
    and the total gain (0 = no better than random)."""
    d = cate.set_index(config.FIELD_ID).join(observed, how="inner").sort_values("cate", ascending=False)
    n, total = len(d), d["observed_gain"].sum()
    share = np.arange(0, n + 1) / n
    model = np.r_[0, d["observed_gain"].cumsum().to_numpy()]
    random = share * total
    curve = pd.DataFrame({"share_of_fields": share, "model": model, "random": random})
    area = float(np.trapezoid(model - random, share) / abs(total)) if total else float("nan")
    return curve, area


def cate_shap(est, Xf: pd.DataFrame, seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, float]:
    """Mean absolute SHAP value of each covariate for the predicted gain.

    Uses shap's model-agnostic permutation explainer on the forest's own predictions, with a
    100-field background sample. econml's built-in SHAP for this forest did not reconstruct the
    predictions (errors up to 1.3 t/ha, notebook 05), so it is not used. Returns the table and the
    largest reconstruction error (base value + SHAP values vs. prediction), which should be ~0.
    """
    import contextlib
    import io

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # tqdm's "IProgress not found" notice on import
        import shap

    X = Xf.to_numpy(dtype=float)
    predict = lambda A: est.effect(np.asarray(A, dtype=float)).ravel()
    with contextlib.redirect_stderr(io.StringIO()), warnings.catch_warnings():  # hide SHAP's progress chatter
        warnings.simplefilter("ignore")
        explainer = shap.Explainer(predict, shap.maskers.Independent(X, max_samples=100), algorithm="permutation",
                                   feature_names=list(Xf.columns), seed=seed)
        e = explainer(X, max_evals=2 * X.shape[1] + 1, silent=True)
    error = float(np.abs(np.asarray(e.base_values).ravel() + e.values.sum(axis=1) - predict(X)).max())
    table = (pd.DataFrame({"feature": Xf.columns, "mean_abs_shap": np.abs(e.values).mean(axis=0)})
             .sort_values("mean_abs_shap", ascending=False, ignore_index=True))
    return table, error


def field_level_analysis(df: pd.DataFrame, Xf: pd.DataFrame, seed: int = config.RANDOM_STATE) -> dict:
    """Part B in one call: cross-fitted predictions, calibration test, group gains, Qini, verdict."""
    cate = cross_fitted_cate(df, Xf, seed=seed)
    obs = observed_gains(df)
    blp = blp_test(cate, obs)
    g_table, g_diff = gates(cate, obs)
    curve, area = qini_curve(cate, obs)
    return {"cate": cate, "observed": obs, "blp": blp, "gates": g_table, "gates_diff": g_diff,
            "qini_curve": curve, "qini_area": area, "heterogeneity": heterogeneity_verdict(blp, g_diff)}
