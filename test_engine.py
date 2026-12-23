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


# ---------- Day 8: one row per step -> one row per case ----------
def _step_log():
    """2 cases x 3 steps, dates only. Case A waits 1 day before 'Check', case B waits 3 days."""
    import dataset
    rows = [("A", "1. Collect", "2026-12-01", "2026-12-01"), ("A", "2. Check", "2026-12-02", "2026-12-02"),
            ("A", "3. Report", "2026-12-02", "2026-12-03"), ("B", "1. Collect", "2026-12-01", "2026-12-01"),
            ("B", "2. Check", "2026-12-04", "2026-12-04"), ("B", "3. Report", "2026-12-05", "2026-12-05")]
    return dataset, pd.DataFrame(rows, columns=["case_id", "step_name", "step_start", "step_end"])


def test_step_log_is_spotted():
    dataset, df = _step_log()
    assert dataset.guess_steps(df) == {"Case": "case_id", "Step": "step_name", "Start": "step_start", "End": "step_end"}
    assert dataset.guess_steps(pd.read_csv("samples/soda_line_flat.csv")) is None     # one row per case stays as it is


def test_reshape_steps_numbers():
    dataset, df = _step_log()
    out, unit = dataset.reshape_steps(df, "case_id", "step_name", "step_start", "step_end")
    assert unit == "days" and len(out) == 2
    assert out["Total cycle time (days)"].tolist() == [2.0, 4.0]
    assert out["Wait before 2. Check (days)"].tolist() == [1.0, 3.0]
    waits = out.filter(like="Wait before").sum(axis=1)
    assert (waits <= out["Total cycle time (days)"]).all()                           # waiting never beats total time


# ---------- Day 9: any file in, same numbers out ----------
import dataset as _ds


def _flow(path, name=None):
    df = _ds.read(open(path, "rb").read(), name or path)
    d, notes, mode = _ds.prepare(df)
    if mode != "case":
        return d, notes, mode, None
    g = _ds.guess(d)
    return d, notes, mode, _ds.build(d, g["roles"], g["causes"])


def test_soda_numbers_unchanged_by_new_reader():
    """The robust reader must not move a single demo number (n = 236)."""
    assert _ds.read(open("samples/soda_line_flat.csv", "rb").read(), "x.csv").equals(pd.read_csv("samples/soda_line_flat.csv"))
    _, notes, mode, (b, c, _, w) = _flow("samples/soda_line_flat.csv")
    assert (mode, notes, w) == ("case", [], [])
    assert len(b) == 236 and round(b["Cycle min"].sum()) == 23014 and c.sum().sum() == 8018
    assert b["Cycle min"].median() == 95.0 and b["Cycle min"].quantile(0.9) == 133.0


def test_text_times_become_exact_minutes():
    assert [_ds._one_duration(s) for s in ["1:20", "1h 20m", "45 min", "2 days", "abc", "10"]] == [80, 80, 45, 2880, None, None]
    raw = pd.read_csv("samples/tests/messy.csv", sep=";", skiprows=2, encoding="latin-1")
    d, notes, mode, (b, c, _, _) = _flow("samples/tests/messy.csv")
    expect = raw["Durée totale"].str.extract(r"(\d+)h (\d+)m").astype(int)
    assert mode == "case" and len(b) == len(raw)
    assert (b["Cycle min"].values == (expect[0] * 60 + expect[1]).values).all()


def test_start_end_dates_give_total_time():
    raw = pd.read_csv("samples/tests/start_end.csv", parse_dates=["Opened at", "Closed at"])
    _, notes, mode, (b, _, _, w) = _flow("samples/tests/start_end.csv")
    assert ((raw["Closed at"] - raw["Opened at"]).dt.total_seconds().values / 60 == b["Cycle min"].values).all()
    assert any("Assumption" in x for x in w)                      # P10 ideal is labelled, never hidden


def test_no_causes_still_adds_up():
    _, _, _, (b, c, _, _) = _flow("samples/tests/no_causes.csv")
    assert ((b["Cycle min"] - b["Min batch time"]).round(6) == c["Delay beyond ideal"].round(6).values).all()


def test_no_time_file_gives_counts_not_a_bottleneck():
    d, _, mode, out = _flow("samples/tests/no_time.csv")
    assert mode == "none" and out is None
    clues = _ds.count_clues(d)
    assert list(clues)[0] == "Status" and clues["Status"].sum() == 40


def test_bad_files_fail_politely():
    for raw in [b"", bytes(range(256)) * 3]:
        with pytest.raises(ValueError):
            _ds.read(raw, "x.csv")


def test_indian_dates_read_day_first():
    """03/04/2026 in an Indian file is 3 April, not March 4. A wrong guess here would change every time."""
    s = pd.Series(["03/04/2026 10:00", "13/04/2026 12:30"])
    assert _ds.to_dt(s).tolist() == [pd.Timestamp("2026-04-03 10:00"), pd.Timestamp("2026-04-13 12:30")]
    us = pd.Series(["03/04/2026", "04/13/2026"])                  # a second part above 12 = US style
    assert _ds.to_dt(us).tolist() == [pd.Timestamp("2026-03-04"), pd.Timestamp("2026-04-13")]
    df = pd.DataFrame({"case": ["A", "B"], "Opened": ["01/02/2026 09:00", "05/02/2026 09:00"],
                       "Closed": ["02/02/2026 09:00", "05/02/2026 11:00"]})
    d, _, mode = _ds.prepare(df)
    assert d["Total time (min)"].tolist() == [1440.0, 120.0]           # 1 Feb to 2 Feb = 1 day, not 1 month


def test_exam_step_file_matches_hand_count():
    """Real step-log shape: 125 copies x 10 steps. Waits must match the counts done by hand (copy-days)."""
    import os
    path = "samples/tests/exam_steps.csv"
    if not os.path.exists(path):
        pytest.skip("exam_steps.csv not added")
    df = _ds.read(open(path, "rb").read(), path)
    out, unit = _ds.reshape_steps(df, "case_id", "step_name", "step_start", "step_end")
    w = out.filter(like="Wait before").sum()
    assert unit == "days" and len(out) == 125
    assert w.filter(like="Exam Controller").iloc[0] == 387 and w.filter(like="correction").iloc[0] == 238