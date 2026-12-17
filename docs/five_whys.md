# 5 Whys: top 3 downtime causes
Observed = from the data (n = 38 batches). Hypothesis = our guess, to confirm with the line supervisor.

## 1. Machine adjustment (332 min, 23.9%, 12 of 38 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The machine was stopped for adjustment, 12 times for 332 min | Observed |
| Why so much? | 255 of 332 min (7 hits) came on one day, 2024-09-02, mostly on RB-600 and CO-2L | Observed |
| Why that day? | Sep 2 was the first day back after no production on Sep 1, and it was the only RB-600 run in the data (all 7 RB-600 batches). A machine restarting after a break, or set up for a product it rarely runs, needs more tuning | Hypothesis |
| Why do settings take long? | No written standard settings for each product; operators tune by trial and error | Hypothesis |
| Why no standard? | No setup checklist (SOP, standard operating procedure) exists for changeovers | Hypothesis (root cause) |

Possible fix: settings card per product + start-up and changeover checklist.
Check needed: ask the supervisor if a written settings sheet exists.

## 2. Machine failure (254 min, 18.3%, 11 of 38 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The machine broke down 11 times, 254 min in total (about 23 min per hit) | Observed |
| Why so much? | 116 of 254 min (5 hits) came on 2024-08-30, all on CO-600; the rest is spread over all 4 operators | Observed |
| Why did it break 5 times in one day on CO-600? | The machine was not checked or serviced before the run, so small faults grew into breakdowns | Hypothesis |
| Why was it not checked before the run? | There is no preventive maintenance (PM) schedule saying what to check and when | Hypothesis |
| Why is there no PM schedule? | No PM system exists: no owner, no checklist, no audit that it was done | Hypothesis (root cause) |

Possible fix: PM schedule chart (daily, weekly, monthly checks) with a named owner, a work instruction for each check, and PM training for operators.
Check needed (number): today machine failure hits 11 of 38 batches (observed). Target: fewer than 6 of every 38 batches next month, and no day with more than 2 hits.

## 3. Inventory shortage (225 min, 16.2%, 9 of 38 batches)
| Why? | Answer | Label |
|---|---|---|
| Why was time lost? | The line stopped 9 times waiting for materials, 225 min in total (25 min per hit) | Observed |
| Why so much? | It happened on all 5 working days, not one bad day; 108 of 225 min (4 hits) were on CO-600 | Observed |
| Why does it happen every day? | Materials are ordered only after they run out, not before | Hypothesis |
| Why are they ordered late? | Nobody tracks stock against supplier lead time (the days a supplier takes to deliver) | Hypothesis |
| Why is it not tracked? | There is no reorder point (stock level that triggers a new order) or safety stock (spare buffer) set for each material | Hypothesis (root cause) |

Possible fix: set a reorder point and safety stock for each material, sorted by ABC class (A = few costly items checked daily, C = many cheap items checked weekly). Raise purchase orders in advance by supplier lead time. Daily stock monitoring by PPC and purchase.
Check needed (number): today inventory shortage hits 9 of 38 batches (observed). Target: fewer than 4 of every 38 batches next month, and zero hits on CO-600.