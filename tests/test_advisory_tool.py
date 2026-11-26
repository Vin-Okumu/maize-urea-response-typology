"""Tests for the field classifier and the decision tool (notebook 07).

    pytest -q
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config, data  # noqa: E402
from typology import advisory as av  # noqa: E402


def _rule_data(n=200, seed=0):
    """Fields whose type follows the notebook 03 rule: high fertility -> type 2, else altitude split."""
    rng = np.random.default_rng(seed)
    alt = rng.uniform(1300, 2500, n)
    fert = (rng.random(n) < 0.2).astype(float)
    y = np.where(fert > 0, "type 2", np.where(alt > 1900, "type 0", "type 1"))
    X = pd.DataFrame({"alt_m": alt, "slope_pct": rng.uniform(0, 20, n), "fert_rank_code": fert,
                      "soil_color_red": (rng.random(n) < 0.5).astype(float)})
    groups = {"alt_m": ["alt_m"], "slope_pct": ["slope_pct"], "fert_rank_code": ["fert_rank_code"],
              "soil_color": ["soil_color_red"]}
    return X, pd.Series(y), groups


def test_classifier_recovers_a_simple_rule_and_prefers_the_tree():
    X, y, _ = _rule_data()
    table, chosen = av.compare_classifiers(X, y)
    assert chosen == "shallow decision tree"
    assert table.set_index("model").loc["shallow decision tree", "accuracy"] > 0.97


def test_missing_answers_hurt_only_when_the_answer_matters():
    X, y, groups = _rule_data()
    m = av.missing_answer_test(X, y, groups, "shallow decision tree").set_index("missing")
    assert m.loc["fert_rank_code", "accuracy_lost"] > 0.1
    assert m.loc["alt_m", "accuracy_lost"] > 0.1
    assert abs(m.loc["soil_color", "accuracy_lost"]) < 0.02


def test_tree_json_reproduces_sklearn_predictions():
    X, y, _ = _rule_data()
    tree = av.fit_two_question_tree(X, y)
    nodes = av.tree_to_json(tree, av.TWO_QUESTIONS)

    def walk(row):
        n = nodes[0]
        while not n["leaf"]:
            n = nodes[n["left"] if row[n["feature"]] <= n["threshold"] else n["right"]]
        return n["label"]

    pred = X[av.TWO_QUESTIONS].apply(walk, axis=1)
    assert (pred.to_numpy() == tree.predict(X[av.TWO_QUESTIONS])).all()


def test_tool_bootstrap_matches_notebook_06_intervals():
    combined = data.load_combined("sample")
    typology = data.field_table(combined)[[config.FIELD_ID]].assign(field_type=0)
    gains = av.field_gains(data.response_table(combined), typology)
    boot = av.bootstrap_gain_means(gains)
    vcr = av.vcr_by_type(gains)
    row = vcr[(vcr["treatment"] == "D")].iloc[0]
    assert np.percentile(boot["type 0"], 2.5) == pytest.approx(row["gain_ci_low"])
    assert np.percentile(boot["type 0"], 97.5) == pytest.approx(row["gain_ci_high"])
    assert len(boot["all fields"]) == av.VCR_BOOT


def test_written_tool_is_self_contained(tmp_path):
    X, y, _ = _rule_data()
    tree = av.fit_two_question_tree(X, y)
    gains = pd.DataFrame({config.FIELD_ID: [f"f{i}" for i in range(30)],
                          "field_type": ["type 0", "type 1", "type 2"] * 10,
                          "gain_B_vs_A": 0.0, "gain_C_vs_A": 0.2, "gain_D_vs_A": np.linspace(0.2, 0.8, 30)})
    profiles = pd.DataFrame({"type": [0, 1, 2], "description": ["10 fields, a.", "10 fields, b.", "10 fields, c."]})
    payload = av.tool_payload(gains, profiles, tree, [{"text": "x", "source": "y"}], 0.99, "test data")
    assert payload["descriptions"]["type 0"] == "A."  # leading field count removed
    path = tmp_path / "index.html"
    av.write_decision_tool(path, payload)
    html = path.read_text(encoding="utf-8")
    assert "__PAYLOAD__" not in html
    assert not re.search(r'<script[^>]+src=', html)  # no external scripts: works offline
    embedded = json.loads(re.search(r"const D = (\{.*?\});\n", html, re.S).group(1))
    assert set(embedded["groups"]) == {"type 0", "type 1", "type 2", "all fields"}
