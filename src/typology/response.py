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


# =========================================================================== phase 5: planned
def inject_known_response(plots: pd.DataFrame, effect_by_type: dict, type_col: str,
                          seed: int) -> pd.DataFrame:
    """Copy of the data with a known response pattern added, to check that the methods
    recover it (charter assumption 5). Notebook 05.
    """
    raise NotImplementedError("Phase 5, notebook 05")


def field_level_effects(plots: pd.DataFrame, features: list[str], method: str = "causal_forest") -> pd.DataFrame:
    """Each field's estimated gain from D (and C, B) over A, with intervals. Notebook 05."""
    raise NotImplementedError("Phase 5, notebook 05")


def qini_curve(effects: pd.DataFrame, observed_gain: pd.Series) -> pd.DataFrame:
    """How well the estimated effects rank fields by their observed gain. Notebook 05."""
    raise NotImplementedError("Phase 5, notebook 05")
