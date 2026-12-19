# Day 5: To-be map (the line after Phase 1 fixes)

**Status:** Hypothesis. It becomes fact only if the 2-week pilot meets the targets in kpi_plan.md.
**Sample:** n = 236 batches (38 observed + 198 synthetic), Aug 29 to Sep 28 2024.
**Source:** `python to_be_map.py` -> docs/to_be_map.drawio and outputs/to_be_map.png. Cut % are read from FIXES in scenarios.py (A14 v2), likely case.

## What changes vs the as-is map
| Area | As-is | To-be (Phase 1, likely) | New role or control |
|---|---|---|---|
| Inventory shortage | 1501 min | 811 min; target under 25 of 236 hits | PPC + purchase: ABC reorder levels, daily stock check |
| Filling and capping (bottleneck) | 4025 min | 3533 min, still the bottleneck | Operators: in-house training + settings card (SOP) at the filler |
| Syrup mixing (batch change) | 600 min | 480 min | Same training |
| Rework (coding, labeling, label switch) | 1338 min | 1141 min; target 108 or fewer of 236 batches | Same training |
| Machine failure | 1565 min | 1565 min (no change in Phase 1) | Phase 2: maintenance PM checklist (likely 1096 min) |
| Packing (other, conveyor jam) | 554 min | 554 min (no change) | - |
| Whole line | downtime 8018 min; median cycle 95, P90 133 min | downtime 6518 min; median 85, P90 117.1 min | Supervisor: daily KPI board |

## New controls (who does what)
- **Operator training (in-house):** a senior operator or supervisor trains the 4 operators; a settings card (SOP) sits at the filler so adjustments follow one standard.
- **ABC reorder levels:** PPC and purchase set reorder points for A-class items and check stock every day, so batches stop waiting for materials.
- **Daily KPI board:** backlog, median cycle, overdue (over 133 min), rework. Amber: supervisor acts in the same shift. Red: production manager + cause owner within 24 h (kpi_plan.md).
- **Phase 2, PM checklist:** only after Phase 1 passes the pilot.

## Why the bottleneck doesn't move
Filling and capping drops from 4025 to 3533 min but stays the step with the most downtime, so it is still the jam (same finding as Day 4). The script checks this and stops if it ever changes.

## Labels
- Minutes after the fix = as-is minutes x (1 - likely cut), Sourced (A14 v2).
- Roles, hand-offs and controls: Assumed (the data only names operators).
- Cause-to-step A8, order release A9, KPI levels A15, effort A16.
- Results are *linked to* the fixes, not proven.