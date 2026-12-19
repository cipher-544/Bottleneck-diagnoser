# Day 5: KPI plan (alarm levels + who acts)

**Why:** the fixes are borrowed estimates (A14 v2). KPIs tell us, day by day, whether a fix is working. If it is not, we escalate and try the next fix.
**Sample:** n = 236 batches (38 observed + 198 synthetic), 27 working days, Aug 29 to Sep 28 2024.
**Benchmarks:** set from our own data (mentor approved, doubt session 19 Dec 2026). Green = at or better than our typical day (median). Red = as bad as our worst 10% (P90). Amber = in between.

## Terms
- KPI (key performance indicator) = one number checked every day.
- Threshold = the level where colour changes (green / amber / red).
- Escalation = who must act, and by when, when a KPI turns amber or red.
- Overdue batch = a batch whose cycle time is above 133 min (our P90).

## KPI sheet (checked once a day, per line)
| KPI | What it measures | Baseline (our data) | Green | Amber | Red | Red days in our data |
|---|---|---|---|---|---|---|
| Backlog (waiting min) | Minutes batches sat stopped that day | Median 270 min/day | <= 270 | 271-467 | >= 468 | 3 of 27 |
| Median cycle time | Middle batch time that day | 95 min (all 236 batches) | <= 95 | 96-118 | >= 119 | 3 of 27 |
| Overdue batches | Batches with cycle > 133 min that day | 14 of 236 batches | 0 | 1 | >= 2 | 4 of 27 |
| Rework | Batches with an operator-error stop that day | 135 of 236 batches; median 5 a day | <= 4 | 5-7 | >= 8 | 5 of 27 |

Source: `combined.load()`, grouped by Day. Thresholds are Assumed (A15), from our own medians and P90s.

## Escalation (who acts)
| Colour | Who acts | By when | What they do |
|---|---|---|---|
| Green | Nobody | - | Log the number |
| Amber | Shift supervisor | Same shift | Check the top stop cause of the day; fix on the spot (settings card, reload stock) |
| Red | Production manager + cause owner | Within 24 h | Cause owner below runs a quick 5 Whys and logs the action |
| Red 2 days in a row | Plant head | Next morning meeting | Review the fix; switch to the next fix in the ranked proposal |

## Cause owners (from our 5 Whys)
| Top cause | Owner | Linked fix |
|---|---|---|
| Machine adjustment (operator error) | Shift supervisor / in-house trainer | Operator training + settings card (SOP) |
| Machine failure | Maintenance in-charge | Preventive maintenance schedule |
| Inventory shortage | PPC + purchase | ABC reorder levels |

Markdown

## Targets for the 2-week pilot (training + inventory reorder)
| KPI | Now | Target | Basis |
|---|---|---|---|
| Rework batches | 135 of 236 | <= 108 of 236 | Training cuts operating errors 20% (A14 v2) |
| Inventory shortage stops | see five_whys.md | < 25 of 236 | five_whys.md target |
| P90 cycle time | 133.0 min | <= 117 min | Likely case, scenarios.py |
| Red days | 3-5 of 27 per KPI | Fewer than now | Direction only (Hypothesis) |

Machine failure target (< 33 of 236) moves to Phase 2, when preventive maintenance starts.

## If a fix fails
If a KPI stays red after the 2-week pilot, the fix is marked "not confirmed" and the next fix in the ranked proposal is tried. In the app (Days 6-7), new data is uploaded, KPIs are re-checked against these levels, and the AI drafts the next fix, labelled Hypothesis. The AI never makes the numbers; the scripts do.

## Limits
- Levels come from one month of one line, with 198 of 236 batches synthetic. Re-set them after 2 months of real data.
- Rework counts depend on how many batches run that day (1 to 12 a day).
- Overdue (> 133 min) is our P90, not a customer due date; the data has no due dates.