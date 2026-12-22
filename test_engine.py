"""test_engine.py - Day 7 tests for engine.py

Why: if someone changes the maths by mistake, these tests fail and tell us.
Run from the project folder:  python -m pytest -q
The expected numbers are the ones in our docs (n = 236: 38 observed + 198 synthetic).
"""
import pandas as pd
import pytest

from combined import load, split_label
from engine import FIXES, apply_fixes, summary, generic_fixes, idle_cost

PAIR = {"Operator training": 0.20, "Inventory reorder": 0.46}   # likely case, A14 v2


@pytest.fixture(scope="module")
def data():
    batches, causes, _ = load()
    return batches, causes


def test_sample_split(data):
    batches, causes = data
    assert len(batches) == len(causes) == 236
    assert split_label(batches) == "n = 236 (38 observed + 198 synthetic)"


def test_before_numbers(data):
    s = summary(*data)
    assert s["Downtime min"] == 8018
    assert s["Mean cycle"] == 97.5
    assert s["Median cycle"] == 95.0
    assert s["P90 cycle"] == 133.0
    assert s["Batches per day"] == 8.7
    assert s["Top step"] == "Filling and capping"
    assert s["Top step min"] == 4025
    assert s["Extra batches"] == 0          # no fix = no extra batches


def test_training_plus_inventory(data):
    batches, causes = data
    a = summary(batches, apply_fixes(causes, PAIR))
    assert a["P90 cycle"] == 117.1           # 133 -> 117.1
    assert a["Extra batches"] == 16.5        # +16.5 batches
    assert a["Downtime min"] == 6518


def test_fix_never_adds_time(data):
    _, causes = data
    left = apply_fixes(causes, PAIR)
    assert (left <= causes + 1e-9).all().all()
    assert (left >= 0).all().all()


def test_slider_safety(data):
    _, causes = data
    over = apply_fixes(causes, {"Operator training": 5})      # 500 % is clipped to 100 %
    cols = [c for c in FIXES["Operator training"][0] if c in causes.columns]
    assert over[cols].to_numpy().sum() == 0
    under = apply_fixes(causes, {"Operator training": -1})    # negative is clipped to 0 %
    assert under.equals(causes.astype(float))


def test_two_fixes_multiply_not_add():
    causes = pd.DataFrame({"Batch change": [100.0]})
    left = apply_fixes(causes, {"Faster changeovers": 0.5, "Product sequencing": 0.5})
    assert left.iloc[0, 0] == 25.0            # 100 x 0.5 x 0.5, not 100 - 50 - 50 = 0


def test_generic_fixes_for_uploads():
    f = generic_fixes(["Stock out", "Rework"])
    assert f["Cut Stock out"] == (["Stock out"], (0.30, 0.20, 0.10))
    causes = pd.DataFrame({"Stock out": [10.0], "Rework": [10.0]})
    left = apply_fixes(causes, {"Cut Stock out": 0.20}, f)
    assert list(left.iloc[0]) == [8.0, 10.0]


def test_empty_data_returns_none():
    empty = pd.DataFrame(columns=["Day", "Cycle min", "Min batch time"])
    assert summary(empty, pd.DataFrame()) is None


def test_idle_cost():
    assert idle_cost(26 * 480) == 22500       # one full month idle = one month's wage
    assert idle_cost(0) == 0
