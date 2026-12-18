 Day 4: What-if scenarios

**Question:** Which 1-2 fixes give this line the most extra batches?
**Sample:** Combined n = 236 batches (38 observed + 198 synthetic), Aug 29 to Sep 28 2024, 27 working days.
**Source:** `python scenarios.py` -> outputs/scenarios.csv and outputs/scenario_tradeoffs.csv.

## Labels
- **Combined** = calculated from all 236 batches.
- **Assumed** = our estimate, not measured (cut % in A14, trade-offs).
- Synthetic batches copy real cause mixes, so they add precision, not new truth. Results are *linked to* the fixes, not proven.

## Method (how we model a scenario)
1. Each fix only touches the causes it can shrink (for example, preventive maintenance touches machine failure, conveyor belt jam and calibration error).
2. Each fix cuts those minutes by a best / likely / worst % (A14, Assumed).
3. When two fixes touch the same cause, the second works on what is left: 600 min cut 50% then 50% leaves 150 min, not 0. Savings are never simply added.
4. Same clock time as the real run (23014 min). Shorter batches means more batches fit: batches possible = 23014 / new mean cycle time (same method as capacity.py).
5. Downstream check: after each fix, which step has the most downtime left.

## Before (as-is, Combined)
| Metric | Value |
|---|---|
| Downtime | 8018 min |
| Mean / median / P90 cycle | 97.5 / 95.0 / 133.0 min |
| Batches | 236 (8.7 per day) |
| Worst step | Filling and capping, 4025 min |

## After: single fixes (Combined, cut % Assumed)
| Fix | Likely min saved | Likely extra batches | Range (worst to best) | P90 cycle (likely) |
|---|---|---|---|---|
| Operator training | 1012 | 10.8 | 4.2 to 17.9 | 128.2 min |
| Inventory reorder | 750 | 8.0 | 4.7 to 11.3 | 120.0 min |
| Preventive maintenance | 575 | 6.0 | 3.0 to 10.3 | 124.0 min |
| Faster changeovers | 318 | 3.3 | 1.6 to 5.0 | 130.0 min |
| Product sequencing | 238 | 2.5 | 0.8 to 4.1 | 130.0 min |

## After: combined fixes (Combined, cut % Assumed)
| Scenario | Likely min saved | Likely extra batches | Range (worst to best) | Batches per day (likely) |
|---|---|---|---|---|
| Inventory reorder + Preventive maintenance | 1325 | 14.4 | 7.8 to 22.6 | 9.3 |
| Operator training + Preventive maintenance | 1569 | 17.3 | 7.3 to 29.1 | 9.4 |
| All five fixes | 2665 | 30.9 | 14.6 to 49.1 | 9.9 |

## Sensitivity (best / likely / worst)
Sensitivity analysis = checking how the answer changes when our guesses change.
- The ranking of single fixes stays almost the same in all three cases: training is first in best and likely; in the worst case, inventory reorder (4.7) slightly beats training (4.2).
- Operator training has the widest range (4.2 to 17.9), because it touches the most minutes (4046 of 8018) but its cut % is the least certain.
- Inventory reorder has the narrowest range and the biggest P90 drop (133.0 to 120.0 min), because it removes stops that happen on 25 of 27 days.

## Does the jam move downstream?
No. After every scenario, Filling and capping is still the step with the most downtime left (4025 min as-is; 2888 min after training + PM, likely). No other step overtakes it, so fixing one cause does not just move the jam to another step. (Cause -> step mapping is Assumed, A8.)

## Trade-offs (Assumed, qualitative)
| Fix | Cost | Workload | Quality |
|---|---|---|---|
| Operator training | Medium: trainer time, line stops for sessions | High at start, then lower | Better: fewer spills and coding errors |
| Inventory reorder | Medium: cash tied up in safety stock | Low: daily stock check by PPC and purchase | Neutral; risk of expired stock if overstocked |
| Preventive maintenance | Medium: planned stops, spare parts | Medium: daily/weekly/monthly PM checklist | Better: fewer faulty fills |
| Faster changeovers | Low to medium: tools, kits, SOP | Medium: practice and checklists | Risk: rushed changeovers -> calibration errors |
| Product sequencing | Low: planning only | Low for line, more for PPC | Neutral; risk of late orders if batches wait |

## Answer to the core question
**Operator training + preventive maintenance** gives the most extra batches of any 1-2 fix pair: likely 17.3 more (range 7.3 to 29.1), about 236 -> 253 batches in the same time. Both match the root causes in our 5 Whys (lack of knowledge, awareness and training; no PM schedule; internal audit not done).
**Quick win alongside:** inventory reorder, the most predictable single fix (narrowest range, P90 133.0 -> 120.0 min).

## Limits
- Cut % are Assumed (A14); to confirm with the mentor and, in real life, with a 2-week pilot and a KPI target.
- n = 236 includes 198 synthetic batches copied from 38 real ones.
- Faster changeovers and product sequencing touch the same 795 min, so doing both gives less than their sum.