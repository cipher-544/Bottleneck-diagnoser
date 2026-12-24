# Opsight: Bottleneck Diagnoser

Track: AI Operations Bottleneck Diagnoser.

**What it does:** finds where a repeatable process loses time, where work gets repeated (rework), and which 1-2 changes give the most extra throughput. Built on a soda bottling line, and the app works on any process table you upload.

**Core question:** which 1-2 fixes give this line the most extra batches in the same clock time?
**Answer (Hypothesis until a 2-week pilot):** operator training + inventory reorder, about **+16.5 extra batches** (likely case; range 9.1 to 24.4), n = 236. Bottleneck step: **Filling and capping** (4025 of 8018 downtime min).

**Live app:** https://bottleneck-diagnoser.streamlit.app/

## The data: one sample, always shown as a split

- **n = 236 batches = 38 observed + 198 synthetic**, 29 Aug to 28 Sep 2024, 27 working days.
- Observed: the public Maven Analytics "Manufacturing Downtime" dataset ([provenance](docs/provenance.md)).
- Synthetic: copies built from the 38 real batches (`generate_synthetic.py`). They add precision, not new truth.
- Every script loads the same sample through `combined.load()`.
- Labels used everywhere: **Observed / Synthetic / Combined**, **Fact / Hypothesis / Assumed**. Shift and operator results are "linked to" a delay, never "caused by" it.

## Key numbers (n = 236: 38 observed + 198 synthetic)

| Metric | Value |
|---|---|
| Clock time used | 23014 min |
| Downtime | 8018 min |
| Cycle time mean / median / P90 | 97.5 / 95.0 / 133.0 min |
| Throughput (completed batches ÷ observation period) | 236 ÷ 27 days = 8.7 a day |
| Batches with any stop | 205 of 236 |
| Rework (operator-error stop) | 135 of 236 |
| P90 after training + inventory (likely) | 117.1 min |

Source: `outputs/metrics_summary.csv`, `outputs/scenarios.csv`. Median and P90 are always shown next to the mean, so outliers can't hide. All numbers come from scripts; the AI never makes numbers.

## The four deliverables

1. **Process maps:** as-is [docs/as_is_map.drawio](docs/as_is_map.drawio) ([png](outputs/as_is_map.png)), to-be [docs/to_be.md](docs/to_be.md) ([png](outputs/to_be_map.png))
2. **Metrics + bottleneck:** [outputs/metrics_summary.csv](outputs/metrics_summary.csv), [outputs/capacity_check.csv](outputs/capacity_check.csv), [outputs/pareto.png](outputs/pareto.png)
3. **Root causes:** [docs/root_cause_notes.md](docs/root_cause_notes.md), [docs/five_whys.md](docs/five_whys.md), [outputs/fishbone.png](outputs/fishbone.png)
4. **Ranked proposal:** [docs/proposal.md](docs/proposal.md), [docs/scenarios.md](docs/scenarios.md), [docs/kpi_plan.md](docs/kpi_plan.md)

Also: [assumptions](docs/assumptions.md), [scope](docs/scope.md).

## Requirements checklist

| Requirement | Where |
|---|---|
| Process bounded: start/end, unit of work, owner | [docs/scope.md](docs/scope.md) |
| As-is map: roles, hand-offs, queues, decisions | [docs/as_is_map.drawio](docs/as_is_map.drawio), `as_is_map.py` |
| Labelled dataset (observed vs synthetic) | [docs/provenance.md](docs/provenance.md), `combined.py` |
| Cycle time, waiting time, throughput, delay frequency | `metrics.py` → [outputs/metrics_summary.csv](outputs/metrics_summary.csv) |
| Pareto + 5 Whys → root causes | `pareto.py`, [docs/five_whys.md](docs/five_whys.md), [docs/root_cause_notes.md](docs/root_cause_notes.md) |
| To-be process | [docs/to_be.md](docs/to_be.md), [docs/to_be_map.drawio](docs/to_be_map.drawio) |
| Segment by day, shift, product, operator | `outputs/split_by_*.csv` |
| Cause-and-effect + capacity analysis (bottleneck vs symptom) | `fishbone.py`, `capacity.py` → [outputs/capacity_check.csv](outputs/capacity_check.csv) |
| Scenarios with throughput / cycle-time impact | `scenarios.py`, [docs/scenarios.md](docs/scenarios.md) |
| KPI plan with thresholds and escalation | [docs/kpi_plan.md](docs/kpi_plan.md) |
| Brownie: map checked against all 236 batches | `map_check.py` → [outputs/map_mismatches.txt](outputs/map_mismatches.txt) |
| Brownie: before/after with sensitivity (best / likely / worst) | [docs/scenarios.md](docs/scenarios.md) |
| Brownie: trade-offs (cost, workload, quality) | [outputs/scenario_tradeoffs.csv](outputs/scenario_tradeoffs.csv) |
| Assumptions, all labelled | [docs/assumptions.md](docs/assumptions.md) |

## Run it yourself (Windows PowerShell, Python 3.12)

```powershell
git clone https://github.com/cipher-544/Bottleneck-diagnoser
cd Bottleneck-diagnoser
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q        # 19 tests check the key numbers
streamlit run app.py       # opens the app in your browser
```

Mac/Linux: use `source venv/bin/activate` instead of the Activate line.

**Optional AI key:** the "New problem" tab drafts a plan with AI if you create `.streamlit/secrets.toml` with `NVIDIA_API_KEY = "your-key"` (free key from build.nvidia.com). Without a key it shows a plain template, so the app always works.

**Re-make the outputs (optional):** `python metrics.py`, `python pareto.py`, `python fishbone.py`, `python as_is_map.py`, `python capacity.py`, `python scenarios.py`, `python to_be_map.py`.

## The app (Opsight)

- **Overview:** key numbers, daily KPIs with green / amber / red levels.
- **Causes:** which causes and steps lose the most minutes.
- **Operator × cause:** where delays are linked to operators (linked to, not caused by).
- **Fix simulator (What-if):** switch fixes on, move the cut %, see extra batches, P90 and ₹ idle-wage cost. Pilot check: upload pilot data to see if the fix really worked.
- **New problem:** describe any slow process; get draft steps, causes and data to collect, all labelled Hypothesis.
- **Data source (sidebar):** upload any CSV or Excel, match the columns, and every tab re-runs on it.

## Next action

Run a 2-week pilot of training + inventory reorder. Targets: rework 108 or fewer of 236, inventory-shortage stops under 25 of 236, P90 117 min or less. Upload the pilot data in the Pilot check to turn the Hypothesis into a Fact, or drop it.

## Proof it works
- `notebooks/soda_line_analysis.ipynb`: pandas analysis of the soda line, n = 236 batches (Fact / Hypothesis / Test)
- `stress_test.py`: 20 kinds of file with a known bottleneck; 18 of 20 found, the other 2 give a warning
- Run:

```
python stress_test.py
python -m pytest -q test_engine.py
```