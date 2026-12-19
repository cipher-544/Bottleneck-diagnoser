# Day 4: What-if scenarios

**Question:** Which 1-2 fixes give this line the most extra batches?
**Sample:** n = 236 batches (one sample space: 38 observed + 198 synthetic), Aug 29 to Sep 28 2024, 27 working days.
**Source:** `python scenarios.py` -> outputs/scenarios.csv and outputs/scenario_tradeoffs.csv.

## Labels
- **Sourced** = cut % taken from published studies (A14 v2 in assumptions.md).
- **Assumed** = our estimate (sequencing best/worst, trade-off notes, Indian wage range, training policy).
- Results are *linked to* the fixes, not proven. Studies come from other plants, so these are borrowed estimates.

## Method (how we model a scenario)
1. Each fix only touches the causes it can shrink (for example, preventive maintenance touches machine failure, conveyor belt jam and calibration error).
2. Each fix cuts those minutes by a best / likely / worst % (A14 v2).
3. When two fixes touch the same cause, the second works on what is left: 600 min cut 50% then 50% leaves 150 min, not 0. Savings are never simply added.
4. Same clock time as the real run (23014 min). Shorter batches means more batches fit: batches possible = 23014 / new mean cycle time (same method as capacity.py).
5. Downstream check: after each fix, which step has the most downtime left.

## Evidence for each cut (A14 v2)
| Fix | Cut best / likely / worst | Evidence |
|---|---|---|
| Operator training | 30 / 20 / 10% | Standardized work + basic training cut operating errors 20% (IJRES 2025, Peru SME) |
| Inventory reorder | 63 / 46 / 30% | ABC-XYZ (Q,R) cut stockouts 45.8% (JUIT 2026); ABC-VED safety stock cut stockouts 62.66% (2026) |
| Preventive maintenance | 48 / 30 / 15% | PM-reliant plants: 48.5% less unplanned downtime (NIST, Thomas and Weiss 2021); planned maintenance pilot: -15% (IJRES 2025) |
| Faster changeovers | 48 / 31 / 20% | SMED on bottling lines: 47.68%, 31%, 20% (JPR2R 2024; IJIE 2025; IEOM 2017) |
| Product sequencing | 25 / 17 / 10% | Product grouping cut setup time 17% (MIT thesis 2010); best/worst Assumed |

## Before (as-is)
| Metric | Value |
|---|---|
| Downtime | 8018 min |
| Mean / median / P90 cycle | 97.5 / 95.0 / 133.0 min |
| Batches | 236 (8.7 per day) |
| Worst step | Filling and capping, 4025 min |

## After: single fixes
| Fix | Likely min saved | Likely extra batches | Range (worst to best) | P90 cycle (likely) |
|---|---|---|---|---|
| Operator training | 809 | 8.6 | 4.2 to 13.1 | 128.6 min |
| Inventory reorder | 690 | 7.3 | 4.7 to 10.1 | 120.0 min |
| Preventive maintenance | 575 | 6.0 | 3.0 to 9.8 | 124.0 min |
| Faster changeovers | 246 | 2.6 | 1.6 to 4.0 | 130.0 min |
| Product sequencing | 135 | 1.4 | 0.8 to 2.1 | 130.0 min |

## After: combined fixes
| Scenario | Likely min saved | Likely extra batches | Range (worst to best) | P90 cycle (likely) |
|---|---|---|---|---|
| Operator training + Inventory reorder | 1500 | 16.5 | 9.1 to 24.4 | 117.1 min |
| Operator training + Preventive maintenance | 1370 | 14.9 | 7.3 to 23.7 | 124.0 min |
| Inventory reorder + Preventive maintenance | 1265 | 13.7 | 7.8 to 20.8 | 120.0 min |
| Training + Inventory + PM | 2061 | 23.2 | 12.3 to 36.0 | 117.1 min |
| All five fixes | 2332 | 26.6 | 14.6 to 40.7 | - |

## Sensitivity (best / likely / worst)
Sensitivity analysis = checking how the answer changes when our guesses change.
- Training leads in best (13.1) and likely (8.6) cases; in the worst case, inventory reorder (4.7) slightly beats training (4.2).
- Of the three big fixes, inventory reorder has the narrowest range (4.7 to 10.1) and the biggest P90 drop (133.0 to 120.0 min), because it removes stops that happen on 25 of 27 days.
- The two best pairs are close: training + PM likely 14.9, inventory + PM likely 13.7. Inventory + PM has the better worst case (7.8 vs 7.3).

## Does the jam move downstream?
No. After every scenario, Filling and capping is still the step with the most downtime left (4025 min as-is; 3008 min after training + PM, likely). No other step overtakes it. (Cause -> step mapping is Assumed, A8.)

## Costs in India (for the trade-off)
| Item | Figure | Source |
|---|---|---|
| Operator wage | Rs 20,000 to 25,000 a month, likely Rs 22,500 (Rs 1.60 to 2.00 a minute) | Assumed (our estimate); legal floor Rs 18,500.81 skilled, Haryana notification 9 Apr 2026 |
| Operator training | No fee: in-house, by a senior operator or supervisor | Assumed policy |
| Supervisor and above | External, cost varies by post and course (not averaged) | Assumed policy |
| Cost of money for safety stock | 8.95% a year | SBI 1-year MCLR, 15 Dec 2026 |
| Total carrying cost of stock | 10 to 35% of stock value a year | APICS Dictionary, 18th ed. |
| PM spending | +81.7% maintenance spend, but -51.8% failure costs | NIST, Thomas and Weiss 2021 |

- Training the 4 operators costs no fee; the only cost is the trainer's time off the line.
- Idle wages over all 8018 downtime min: Rs 12,849 to 16,062 per worker. The bigger loss is lost batches x margin per batch, which needs the plant's price data.

## Trade-offs
| Fix | Cost | Workload | Quality |
|---|---|---|---|
| Operator training | No fee for operators (in-house); external cost only for supervisor and above | High at start, then lower | Better: operating errors -20% in the study |
| Inventory reorder | Medium: stock costs 10-35% of its value a year to hold | Low: daily stock check by PPC and purchase | Neutral; risk of expired stock if overstocked |
| Preventive maintenance | Medium: more maintenance spend, fewer failure costs | Medium: daily/weekly/monthly PM checklist | Better: PM plants had far fewer defects (NIST) |
| Faster changeovers | Low: in-house SMED practice, tools and SOP | Medium: practice and checklists | Risk: rushed changeovers -> calibration errors |
| Product sequencing | Low: planning only | Low for line, more for PPC | Neutral; risk of late orders if batches wait |

## Answer to the core question
**Operator training + inventory reorder** gives the most extra batches of any pair: likely 16.5 more (range 9.1 to 24.4), about 236 -> 252 batches in the same time, and P90 cycle drops from 133.0 to 117.1 min. It also has the best worst case of the three pairs (9.1). The two fixes touch different causes (operator errors vs inventory shortage), so nothing is cut twice. Training is the cheapest fix, since operators are trained in-house. Both match our 5 Whys root causes (lack of knowledge and training; no ABC planning, PPC/purchase coordination lacking).
**Next step up:** add preventive maintenance, likely 23.2 extra (12.3 to 36.0).
(Updated 19 Dec 2026: the Day 4 version only tested training + PM, which gives 14.9.)

## Limits
- Cut % come from other plants and countries (A14 v2); confirm with a 2-week pilot and a KPI target.
- n = 236 includes 198 synthetic batches built from 38 real ones.
- Faster changeovers and product sequencing touch the same 795 min, so doing both gives less than their sum.
- Rupee costs use an in-house training policy and an estimated wage; plant-specific costs (spares, stock value, margin, external training for senior staff) are not available.
