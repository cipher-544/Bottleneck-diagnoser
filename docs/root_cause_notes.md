# Root-cause notes (Day 3)

Sample: n = 236 batches (38 observed + 198 synthetic), Aug 29 to Sep 28 2024, 27 working days.
The line used 23014 min of clock time. 14996 min was needed (the minimum batch time) and 8018 min (35%) was lost to downtime.

## 1. The bottleneck: Filling and capping
- Filling and capping loses **4025 of 8018 min (50.2%)**, more than the other 3 steps put together (mixing 2101, labeling 1338, packing 554). Source: outputs/capacity_check.csv.
- Its minutes come from machine adjustment 1809, machine failure 1565, product spill 419 and calibration 232.
- The step each cause belongs to is ASSUMED (A8).

## 2. Proof it's the bottleneck, not just loud
In the same 23014 min (capacity check, outputs/capacity_check.csv):
- Remove filling downtime: **286.0 batches** instead of 236 (+50.0)
- Remove mixing downtime: 259.7 (+23.7)
- Remove labeling downtime: 250.6 (+14.6)
- Remove packing downtime: 241.8 (+5.8)
- Remove all downtime: 362.2 (+126.2)

Fixing filling alone gives more than twice the gain of the next step. The gains don't add up (50.0 + 23.7 + 14.6 + 5.8 is not 126.2), because each one is measured against the same clock time.

## 3. The symptom trap
- Filling is the worst step in only **86 of 236** batches, so in 150 of 236 it is not the worst one (outputs/map_mismatches.txt).
- It is still the bottleneck because it loses the most minutes **in total**: it has downtime in 135 of 236 batches, and its stops are long (machine failure averages about 24 min per hit).
- A step that looks bad in one batch is a symptom. The bottleneck is the step that limits how many batches the line can make overall.
- All 4 operators lose the most time at filling (outputs/map_check_operators.csv), so it's linked to the machine and the process, not to one person.

## 4. Three root causes (from docs/five_whys.md)
1. **Machine adjustment (1809 min, 68 of 236 batches):** no setup checklist or standard settings per product, worst on RB-600 and CO-2L. *Hypothesis*
2. **Machine failure (1565 min, 65 of 236):** no preventive maintenance system, so there's no owner, no checklist and no audit; worst on CO-600. *Hypothesis*
3. **Inventory shortage (1501 min, 56 of 236):** no reorder point or safety stock per material, so it hits on 25 of 27 days; worst on CO-600. *Hypothesis*

Together these 3 are 4875 of 8018 min (60.8%) (outputs/pareto.csv).

## Caveat
Causes are **linked to** downtime, not proven to cause it. They need checking with the line supervisor. The 198 synthetic batches copy the cause mix of the 38 real ones (A12), so they add precision, not new truth. Day-level clues (Sep 2 RB-600 run, Aug 30 CO-600 failures) come from the real 38 only.