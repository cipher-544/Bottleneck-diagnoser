# 5 Whys: top 3 downtime causes

Sample: n = 236 batches (38 observed + 198 synthetic), Aug 29 to Sep 28 2024, 27 working days. Total downtime 8018 min.
Labels:
- **Combined** = from all 236 batches (outputs/pareto.csv).
- **Observed** = from the 38 real batches only. Used for day-level clues, because synthetic days are copies of real batches and can't explain what happened on a day.
- **Hypothesis** = our guess, to confirm with the line supervisor.

Synthetic batches copy the cause mix of real batches, so they add precision, not new truth. Causes are *linked to* downtime, not proven to cause it.

## 1. Machine adjustment (1809 min, 22.6%, 68 of 236 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The machine was stopped for adjustment 68 times, 1809 min in total (about 27 min per hit) | Combined |
| Why so much? | It is linked to products more than to people: RB-600 has 835 of 1809 min (26 hits) and CO-2L has 450 min (11 hits). All 4 operators lose time to it (288 to 624 min each) | Combined |
| Where did the pattern start? | 255 of the 332 real minutes (7 hits) came on one day, 2024-09-02, mostly on RB-600 and CO-2L. That was the first day back after no production on Sep 1, and the only RB-600 run in the real data | Observed |
| Why do some products need so much tuning? | A machine set up for a product it rarely runs, or restarting after a break, needs more tuning. There are no written standard settings for each product, so operators tune by trial and error | Hypothesis |
| Why no standard? | No setup checklist (SOP, standard operating procedure) exists for changeovers and start-ups | Hypothesis (root cause) |

Possible fix: a settings card for each product, plus a start-up and changeover checklist. Start with RB-600 and CO-2L.
Check needed: ask the supervisor whether a written settings sheet exists.

## 2. Machine failure (1565 min, 19.5%, 65 of 236 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The machine broke down 65 times, 1565 min in total (about 24 min per hit) | Combined |
| Why so much? | It is spread out, not one bad day: it hit on 22 of 27 days, and on 13 of those days it hit more than 2 times. CO-600 has 887 of 1565 min (36 hits) | Combined |
| Where did the pattern start? | 116 of the 254 real minutes (5 hits) came on 2024-08-30, all on CO-600 | Observed |
| Why does it break so often? | The machine is not checked or serviced before runs, so small faults grow into breakdowns | Hypothesis |
| Why is it not checked? | There is no preventive maintenance (PM) schedule saying what to check and when | Hypothesis |
| Why is there no PM schedule? | No PM system exists: no owner, no checklist, no audit that it was done | Hypothesis (root cause) |

Possible fix: a PM schedule chart (daily, weekly and monthly checks) with a named owner, a work instruction for each check, and PM training for operators. Start with the CO-600 setup.
Check needed (number): today, machine failure hits 65 of 236 batches (Combined). Target: fewer than 33 of every 236 batches (half), and no day with more than 2 hits (today it's 13 of 27 days). These are targets, not results.

## 3. Inventory shortage (1501 min, 18.7%, 56 of 236 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The line stopped 56 times waiting for materials, 1501 min in total (about 27 min per hit) | Combined |
| Why so much? | It happens almost every day: on 25 of 27 days. CO-600 has 868 of 1501 min (29 hits) | Combined |
| Is this only a synthetic pattern? | No. It also hit on all 5 real working days, with 108 of 225 real minutes on CO-600 | Observed |
| Why does it happen every day? | Materials are ordered only after they run out, not before | Hypothesis |
| Why are they ordered late? | Nobody tracks stock against supplier lead time (the days a supplier takes to deliver) | Hypothesis |
| Why is it not tracked? | There is no reorder point (the stock level that triggers a new order) or safety stock (a spare buffer) set for each material | Hypothesis (root cause) |

Possible fix: set a reorder point and safety stock for each material, sorted by ABC class (A = the few costly items, checked daily; C = the many cheap items, checked weekly). Raise purchase orders early, based on supplier lead time. PPC and purchase monitor stock daily. Start with CO-600 materials.
Check needed (number): today, inventory shortage hits 56 of 236 batches (Combined). Target: fewer than 25 of every 236 batches, and zero hits on CO-600. These are targets, not results.