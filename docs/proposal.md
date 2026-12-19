# Day 5: Ranked proposal (effort vs impact)

**Question:** In what order should the plant try the fixes?
**Sample:** n = 236 batches (38 observed + 198 synthetic), 27 working days, Aug 29 to Sep 28 2024.
**Impact** = likely extra batches in the same clock time (scenarios.py, cut % Sourced, A14 v2).
**Effort** = money + people + time to start (Assumed, A16):
- Low = no new spending, starts within 1 week.
- Medium = some spending or a new routine for a team, 2-4 weeks to start.
- High = big spending or new systems, over a month.

## Ranking
| Rank | Fix | Impact: likely extra batches (worst to best) | Effort | Why this rank |
|---|---|---|---|---|
| 1 | Operator training | 8.6 (4.2 to 13.1) | Low: in-house, no fee; only trainer time | Biggest impact, least effort. Hits operator-error causes (4046 min) |
| 2 | Inventory reorder (ABC levels) | 7.3 (4.7 to 10.1) | Medium: ABC classes, reorder levels, stock holding cost 10-35% a year | Most predictable fix; biggest P90 drop (133.0 to 120.0 min); shortages hit 25 of 27 days |
| 3 | Preventive maintenance | 6.0 (3.0 to 9.8) | Medium: PM checklist; +81.7% maintenance spend but -51.8% failure costs (NIST 2021) | Good impact, but widest range and more spending |
| 4 | Product sequencing | 1.4 (0.8 to 2.1) | Low: planning only | Small, but almost free |
| 5 | Faster changeovers (SMED) | 2.6 (1.6 to 4.0) | Medium: practice, tools, SOP | Small, and shares the same 795 min with sequencing |

## Effort vs impact (quadrant)
| | Low effort | Medium effort |
|---|---|---|
| **High impact (6+ batches)** | Operator training (quick win) | Inventory reorder, Preventive maintenance (big bets) |
| **Low impact (under 3)** | Product sequencing (fill-in) | Faster changeovers (later) |

## Plan in phases
| Phase | Fixes | Likely extra batches (worst to best) | Check with |
|---|---|---|---|
| 1: 2-week pilot | Training + inventory reorder | 16.5 (9.1 to 24.4) | kpi_plan.md pilot targets |
| 2: if Phase 1 passes | Add preventive maintenance | 23.2 (12.3 to 36.0) | Machine failure < 33 of 236 |
| 3: later | Add sequencing, then changeovers | All five: 26.6 (14.6 to 40.7) | Batch change and label switch minutes |

## Why training + inventory first (not training + PM)
- More extra batches: likely 16.5 vs 14.9.
- Safer worst case: 9.1 vs 7.3.
- Bigger P90 drop: 133.0 to 117.1 min vs 124.0 min.
- No overlap: training and inventory reorder touch different causes, so no minutes are cut twice. Training and PM both touch calibration error, so part of PM's cut is lost.

## If a phase fails
If a KPI stays red after the pilot, the fix is marked "not confirmed" and the next rank is tried (kpi_plan.md). Results are *linked to* the fixes; the pilot is the test.

## Assumptions
- A14 v2: cut % from studies in other plants (Sourced).
- A16: effort levels are our estimate (Assumed).
- Costs: in-house training policy (Assumed); NIST 2021 and APICS for PM and stock costs.