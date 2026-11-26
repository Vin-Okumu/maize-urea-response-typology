"""Objective 3: targeting economics, field-type classifier and decision tool
(notebooks 06-07, charter phases 6-7).

Phase 6 (notebook 06) is built: value-cost ratios by type with uncertainty, an honest
(cross-validated) comparison of uniform and targeted rules, decision D4, price sensitivity and
trial priorities. Phase 7 functions are planned.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from . import config

ARMS = ["A", "B", "C", "D"]            # A = 50 kg/ha at V6, the baseline (no extra cost)
EXTRA_UREA_KGHA = 50                   # B, C and D use 50 kg/ha more Urea than A
VCR_BOOT = 2000
CV_FOLDS = 5
CV_REPEATS = 20
TREE_DEPTH = 2
CURRENT_SCENARIO = "Current, subsidised urea (2026)"


# =========================================================================== money terms
def scenario(name: str) -> config.PriceScenario:
    return next(s for s in config.PRICE_SCENARIOS if s.name == name)


def value_cost_ratio(gain_tha, s: config.PriceScenario):
    """Value of the extra maize / cost of the extra Urea (partial budget, as in project 1)."""
    return np.asarray(gain_tha) * 1000 * s.maize_rwf_per_kg / (EXTRA_UREA_KGHA * s.urea_rwf_per_kg)


def net_benefit(gain_tha, s: config.PriceScenario):
    """Value of the extra maize minus the cost of the extra Urea, RWF per hectare."""
    return np.asarray(gain_tha) * 1000 * s.maize_rwf_per_kg - EXTRA_UREA_KGHA * s.urea_rwf_per_kg


def break_even_urea_price(gain_tha, maize_rwf_per_kg, vcr: float = config.VCR_THRESHOLD):
    """Urea price (RWF/kg) at which the VCR equals the threshold."""
    return np.asarray(gain_tha) * 1000 * maize_rwf_per_kg / (EXTRA_UREA_KGHA * vcr)


# =========================================================================== field-level gains
def field_gains(response: pd.DataFrame, typology: pd.DataFrame, exclude_flagged: bool = False) -> pd.DataFrame:
    """One row per field with both plots present for every arm: field type and observed gains of
    B, C and D over A (t/ha). Fields missing a plot are dropped (they cannot be scored for every rule)."""
    df = response.merge(typology[[config.FIELD_ID, "field_type"]], on=config.FIELD_ID)
    df["field_type"] = df["field_type"].map(lambda t: f"type {int(t)}")
    if exclude_flagged:
        df = df[~df["has_implausible_yield"]]
    cols = [f"gain_{a}_vs_A" for a in "BCD"]
    return df.dropna(subset=cols)[[config.FIELD_ID, "field_type", *cols]].reset_index(drop=True)


def rewards(gains: pd.DataFrame, s: config.PriceScenario) -> pd.DataFrame:
    """Net benefit (RWF/ha) each field would get from each arm, relative to A (A = 0). Every field
    received every arm, so these are the field's own observed outcomes, not model predictions."""
    out = pd.DataFrame({"A": 0.0}, index=gains.index)
    for a in "BCD":
        out[a] = net_benefit(gains[f"gain_{a}_vs_A"], s)
    return out[ARMS]


# =========================================================================== VCR by type
def vcr_by_type(gains: pd.DataFrame, n_boot: int = VCR_BOOT, seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """VCR and net benefit of B, C and D in each type and price scenario. Uncertainty from resampling
    fields within each type; ``p_vcr_below_2`` is the share of resamples with VCR < 2."""
    rng = np.random.default_rng(seed)
    rows = []
    for t, g in gains.groupby("field_type"):
        idx = rng.integers(0, len(g), size=(n_boot, len(g)))
        for arm in "BCD":
            x = g[f"gain_{arm}_vs_A"].to_numpy()
            boot = x[idx].mean(axis=1)
            for s in config.PRICE_SCENARIOS:
                v = value_cost_ratio(boot, s)
                nb = net_benefit(boot, s)
                rows.append({
                    "field_type": t, "treatment": arm, "scenario": s.name, "fields": len(g),
                    "gain_tha": x.mean(), "gain_ci_low": np.percentile(boot, 2.5), "gain_ci_high": np.percentile(boot, 97.5),
                    "vcr": float(value_cost_ratio(x.mean(), s)), "vcr_ci_low": np.percentile(v, 2.5),
                    "vcr_ci_high": np.percentile(v, 97.5), "p_vcr_below_2": float((v < config.VCR_THRESHOLD).mean()),
                    "net_benefit_rwf_ha": float(net_benefit(x.mean(), s)),
                    "nb_ci_low": np.percentile(nb, 2.5), "nb_ci_high": np.percentile(nb, 97.5),
                })
    out = pd.DataFrame(rows)
    out["unprofitable"] = (out["vcr"] < config.VCR_THRESHOLD) & (out["p_vcr_below_2"] > 0.5)
    return out


# =========================================================================== policies
def _best_per_type(train_gains: pd.DataFrame, train_rewards: pd.DataFrame) -> dict:
    means = train_rewards.groupby(train_gains["field_type"]).mean()
    return means.idxmax(axis=1).to_dict()


def _policy_tree(X_train, r_train, seed):
    from econml.policy import PolicyTree

    tree = PolicyTree(max_depth=TREE_DEPTH, min_samples_leaf=config.MIN_TYPE_SIZE, random_state=seed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree.fit(X_train, r_train)
    return tree


def compare_policies(gains: pd.DataFrame, X: pd.DataFrame, s: config.PriceScenario,
                     folds: int = CV_FOLDS, repeats: int = CV_REPEATS,
                     seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Out-of-sample net benefit per hectare of four rules: A everywhere, D everywhere, best treatment
    per field type, and a depth-2 policy tree on field covariates.

    The targeted rules are chosen on 4/5 of the fields and scored on the held-out fifth, repeated
    ``repeats`` times. Each field's score is its own observed net benefit under the arm the rule
    assigns it, averaged over repeats. Returns (per-field scores, summary with 95% CIs of each rule
    and of its difference from D everywhere, using the spread across fields).
    """
    from scipy import stats
    from sklearn.model_selection import KFold

    R = rewards(gains, s)
    Xn = X.loc[gains[config.FIELD_ID]].to_numpy(dtype=float)
    n = len(gains)
    scores = {p: np.zeros(n) for p in ("A everywhere", "D everywhere", "best per field type", "policy tree")}
    scores["A everywhere"] += 0.0
    scores["D everywhere"] += R["D"].to_numpy()
    tree_arms = []
    for rep in range(repeats):
        kf = KFold(folds, shuffle=True, random_state=seed + rep)
        for tr, te in kf.split(np.arange(n)):
            best = _best_per_type(gains.iloc[tr], R.iloc[tr])
            arm = gains.iloc[te]["field_type"].map(best)
            scores["best per field type"][te] += R.iloc[te].to_numpy()[np.arange(len(te)), arm.map(ARMS.index).to_numpy()] / repeats
            tree = _policy_tree(Xn[tr], R.iloc[tr].to_numpy(), seed + rep)
            pick = np.asarray(tree.predict(Xn[te])).astype(int)
            tree_arms.append(pick)
            scores["policy tree"][te] += R.iloc[te].to_numpy()[np.arange(len(te)), pick] / repeats
    per_field = pd.DataFrame({config.FIELD_ID: gains[config.FIELD_ID], "field_type": gains["field_type"], **scores})
    rows = []
    for p in scores:
        x = per_field[p].to_numpy()
        d = x - per_field["D everywhere"].to_numpy()
        half = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n)
        dhalf = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
        rows.append({"rule": p, "scenario": s.name, "fields": n, "net_benefit_rwf_ha": x.mean(),
                     "ci_low": x.mean() - half, "ci_high": x.mean() + half,
                     "vs_D_everywhere_rwf_ha": d.mean(), "vs_D_ci_low": d.mean() - dhalf, "vs_D_ci_high": d.mean() + dhalf,
                     "vs_D_pct": 100 * d.mean() / per_field["D everywhere"].mean()})
    tree_share = pd.Series(np.concatenate(tree_arms)).map(dict(enumerate(ARMS))).value_counts(normalize=True)
    summary = pd.DataFrame(rows)
    summary.attrs["tree_arm_shares"] = tree_share.to_dict()
    return per_field, summary


def in_sample_best_per_type(gains: pd.DataFrame, s: config.PriceScenario) -> dict:
    """The treatment that looks best in each type using all the data (what an in-sample rule would pick)."""
    return _best_per_type(gains, rewards(gains, s))


def d4_decision(policies: pd.DataFrame, vcr: pd.DataFrame, current: str = CURRENT_SCENARIO) -> dict:
    """Charter decision D4 with the rule fixed before notebook 06 was run.

    (a) a targeted rule's out-of-sample net benefit is >= 10% higher than D everywhere AND the
        95% CI of the difference excludes 0; or
    (b) D is unprofitable (VCR < 2 with probability > 50%) in some field type at current prices.
    """
    targeted = policies[policies["rule"].isin(["best per field type", "policy tree"])]
    a = targeted[(targeted["vs_D_pct"] >= 100 * config.TARGETING_MIN_GAIN) & (targeted["vs_D_ci_low"] > 0)]
    d_now = vcr[(vcr["treatment"] == "D") & (vcr["scenario"] == current)]
    b = d_now[d_now["unprofitable"]]
    return {"targeting_worth_it": bool(len(a) or len(b)),
            "clause_a_rules": a["rule"].tolist(), "clause_b_types": b["field_type"].tolist(),
            "best_targeted_vs_D_pct": float(targeted["vs_D_pct"].max()),
            "min_vcr_D_current": float(d_now["vcr"].min()),
            "max_p_vcr_below_2_D_current": float(d_now["p_vcr_below_2"].max())}


# =========================================================================== price sensitivity
def price_sensitivity(gains: pd.DataFrame, urea_prices=np.arange(500, 2501, 50),
                      maize_prices=(237, 400)) -> pd.DataFrame:
    """VCR of D in each type across Urea prices, for the two maize prices in the scenarios."""
    mean_d = gains.groupby("field_type")["gain_D_vs_A"].mean()
    rows = []
    for t, g in mean_d.items():
        for m in maize_prices:
            for u in urea_prices:
                rows.append({"field_type": t, "maize_rwf_per_kg": m, "urea_rwf_per_kg": u,
                             "vcr_D": g * 1000 * m / (EXTRA_UREA_KGHA * u),
                             "break_even_urea_rwf_per_kg": float(break_even_urea_price(g, m))})
    return pd.DataFrame(rows)


# =========================================================================== trial priorities
def trial_priorities(vcr: pd.DataFrame, mdd_tha: float | None, mdd_type: str, target_tha: float = 0.25,
                     field_level_needed_tha: float = 1.5, field_level_target_tha: float = 0.5) -> pd.DataFrame:
    """Approximate scale-ups for the next trial. Precision grows with the square root of the number of
    fields, so halving an interval needs about 4x the fields, and detecting a difference k times smaller
    needs about k^2 times the information. Rough guides, not a formal power analysis."""
    d = vcr[(vcr["treatment"] == "D") & (vcr["scenario"] == CURRENT_SCENARIO)].copy()
    out = pd.DataFrame({
        "field_type": d["field_type"], "fields": d["fields"],
        "D_gain_ci_width_tha": d["gain_ci_high"] - d["gain_ci_low"],
        "fields_to_halve_ci": 4 * d["fields"],
    })
    if mdd_tha is not None:
        n_target = d.loc[d["field_type"] == mdd_type, "fields"].iloc[0]
        out["fields_to_detect_target"] = np.where(out["field_type"] == mdd_type,
                                                  np.ceil(n_target * (mdd_tha / target_tha) ** 2), np.nan)
    out.attrs["field_level_information_multiple"] = (field_level_needed_tha / field_level_target_tha) ** 2
    out.attrs["target_tha"] = target_tha
    return out.reset_index(drop=True)


# =========================================================================== phase 7: classifier
CLASSIFIER_NUMERIC = ["alt_m", "slope_pct", "fert_rank_code"]
CLASSIFIER_CATEGORICAL = ["landscape_pos", "soil_color", config.AGZONE]
TWO_QUESTIONS = ["alt_m", "fert_rank_code"]
CLF_FOLDS = 5
CLF_REPEATS = 10
TREE_MAX_DEPTH = 3
BOOSTING_MARGIN = 0.02   # boosting is used only if more than 2 percentage points more accurate


def classifier_frame(features: pd.DataFrame, typology: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, dict]:
    """On-farm observations (one-hot) and the field type for every field with a type. Also returns
    {feature: [its columns]} so a whole feature can be dropped in the missing-answer test."""
    f = features.set_index(config.FIELD_ID)
    t = typology.set_index(config.FIELD_ID)["field_type"].dropna()
    f = f.loc[t.index]
    X = pd.concat([f[CLASSIFIER_NUMERIC].astype(float),
                   pd.get_dummies(f[CLASSIFIER_CATEGORICAL], dtype=float)], axis=1)
    groups = {c: [c] for c in CLASSIFIER_NUMERIC}
    for c in CLASSIFIER_CATEGORICAL:
        groups[c] = [col for col in X.columns if col.startswith(f"{c}_")]
    y = t.map(lambda v: f"type {int(v)}")
    return X, y, groups


def _models(seed: int) -> dict:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.tree import DecisionTreeClassifier

    return {"shallow decision tree": DecisionTreeClassifier(max_depth=TREE_MAX_DEPTH, random_state=seed),
            "gradient boosting": HistGradientBoostingClassifier(random_state=seed)}


def _cv_scores(model, X, y, seed) -> dict:
    from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate

    cv = RepeatedStratifiedKFold(n_splits=CLF_FOLDS, n_repeats=CLF_REPEATS, random_state=seed)
    s = cross_validate(model, X, y, cv=cv, scoring=["accuracy", "f1_macro"])
    return {"accuracy": float(s["test_accuracy"].mean()), "accuracy_sd": float(s["test_accuracy"].std()),
            "macro_f1": float(s["test_f1_macro"].mean())}


def compare_classifiers(X: pd.DataFrame, y: pd.Series, seed: int = config.RANDOM_STATE) -> tuple[pd.DataFrame, str]:
    """Cross-validated accuracy and macro-F1 of the shallow tree and gradient boosting, and the
    model chosen by the pre-set rule (the tree unless boosting is > 2 points more accurate)."""
    rows = [{"model": name, **_cv_scores(m, X, y, seed)} for name, m in _models(seed).items()]
    table = pd.DataFrame(rows)
    acc = table.set_index("model")["accuracy"]
    chosen = ("gradient boosting" if acc["gradient boosting"] > acc["shallow decision tree"] + BOOSTING_MARGIN
              else "shallow decision tree")
    return table, chosen


def missing_answer_test(X: pd.DataFrame, y: pd.Series, groups: dict, model_name: str,
                        seed: int = config.RANDOM_STATE) -> pd.DataFrame:
    """Accuracy when each observation is unavailable: the model is retrained without that feature."""
    base = _cv_scores(_models(seed)[model_name], X, y, seed)["accuracy"]
    rows = [{"missing": "nothing (all answers)", "accuracy": base, "accuracy_lost": 0.0}]
    for feat, cols in groups.items():
        acc = _cv_scores(_models(seed)[model_name], X.drop(columns=cols), y, seed)["accuracy"]
        rows.append({"missing": feat, "accuracy": acc, "accuracy_lost": base - acc})
    two = _cv_scores(_models(seed)["shallow decision tree"], X[TWO_QUESTIONS], y, seed)["accuracy"]
    rows.append({"missing": "everything except altitude and fertility rating (two questions)",
                 "accuracy": two, "accuracy_lost": base - two})
    return pd.DataFrame(rows)


def fit_two_question_tree(X: pd.DataFrame, y: pd.Series, seed: int = config.RANDOM_STATE):
    """Depth-2 tree on the two questions an officer can always ask: altitude and fertility rating."""
    from sklearn.tree import DecisionTreeClassifier

    return DecisionTreeClassifier(max_depth=2, random_state=seed).fit(X[TWO_QUESTIONS], y)


def tree_rule_text(tree, feature_names: list[str]) -> str:
    from sklearn.tree import export_text

    return export_text(tree, feature_names=list(feature_names), decimals=1)


def tree_to_json(tree, feature_names: list[str]) -> list[dict]:
    """Nodes of a fitted tree, for evaluation in the decision tool (no external libraries)."""
    t = tree.tree_
    nodes = []
    for i in range(t.node_count):
        leaf = t.children_left[i] == t.children_right[i]
        nodes.append({"leaf": bool(leaf),
                      "feature": None if leaf else feature_names[t.feature[i]],
                      "threshold": None if leaf else float(t.threshold[i]),
                      "left": int(t.children_left[i]), "right": int(t.children_right[i]),
                      "label": str(tree.classes_[int(np.argmax(t.value[i][0]))])})
    return nodes


# =========================================================================== phase 7: decision tool
def bootstrap_gain_means(gains: pd.DataFrame, n_boot: int = VCR_BOOT, seed: int = config.RANDOM_STATE) -> dict:
    """Resampled mean D - A gain for each type, drawn exactly as in ``vcr_by_type`` (same seed and
    order, so the tool's intervals equal notebook 06's), plus all fields pooled (seed + 1)."""
    rng = np.random.default_rng(seed)
    out = {}
    for t, g in gains.groupby("field_type"):
        idx = rng.integers(0, len(g), size=(n_boot, len(g)))
        out[t] = g["gain_D_vs_A"].to_numpy()[idx].mean(axis=1)
    x = gains["gain_D_vs_A"].to_numpy()
    idx = np.random.default_rng(seed + 1).integers(0, len(x), size=(n_boot, len(x)))
    out["all fields"] = x[idx].mean(axis=1)
    return out


def tool_payload(gains: pd.DataFrame, profiles: pd.DataFrame, two_q_tree, evidence: list[dict],
                 two_q_accuracy: float, data_label: str) -> dict:
    """Everything the offline tool needs, as plain numbers."""
    boot = bootstrap_gain_means(gains)
    groups = {}
    for t, b in boot.items():
        sub = gains if t == "all fields" else gains[gains["field_type"] == t]
        groups[t] = {"fields": int(len(sub)), "gain": float(sub["gain_D_vs_A"].mean()),
                     "boot": [round(float(v), 4) for v in b]}
    import re

    # Drop the leading field count ("62 fields, ..."): it counts every field of the type, while the
    # tool's table counts fields with all four plots, and showing both would confuse officers.
    desc = {}
    for r in profiles.itertuples():
        text = re.sub(r"^\d+ fields, ", "", r.description)
        desc[f"type {int(r.type)}"] = text[:1].upper() + text[1:]
    least = min((t for t in groups if t != "all fields"), key=lambda t: groups[t]["fields"])
    return {
        "recommendation": config.TREATMENT_LABELS[config.PROJECT1_RECOMMENDATION],
        "extra_urea": EXTRA_UREA_KGHA, "threshold": config.VCR_THRESHOLD, "groups": groups,
        "descriptions": desc, "least_certain": least,
        "scenarios": [{"name": s.name, "urea": s.urea_rwf_per_kg, "maize": s.maize_rwf_per_kg, "source": s.source}
                      for s in config.PRICE_SCENARIOS],
        "current": CURRENT_SCENARIO,
        "tree": tree_to_json(two_q_tree, TWO_QUESTIONS), "tree_accuracy": two_q_accuracy,
        "evidence": evidence, "org": config.ORGANIZATION, "data_label": data_label,
    }


def write_decision_tool(path, payload: dict) -> None:
    """Self-contained offline HTML page (template in ``templates/decision_tool.html``)."""
    import json
    from pathlib import Path

    template = (Path(__file__).parent / "templates" / "decision_tool.html").read_text(encoding="utf-8")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(template.replace("__PAYLOAD__", json.dumps(payload, default=float)), encoding="utf-8")
