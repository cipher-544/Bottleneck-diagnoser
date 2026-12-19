# Assumptions and definitions

Sample: n = 236 batches (38 observed + 198 synthetic), Aug 29 to Sep 28 2024, 27 working days.
Each line: what we assume, why, and what would break if it is wrong.

| # | Assumption | Why we think so | If wrong |
|---|---|---|---|
| A1 | An End Time earlier than its Start Time means the batch ran past midnight. We add the days Excel's marker shows (1900-01-01 = +1, 1900-01-02 = +2), or 1 day if there is no marker | Excel stores next-day times this way; only batch 422148 has a marker (130 min); the longest real batch is 205 min | A batch over 24 h with no marker would be undercounted by a day. The code prints a warning for any batch over 24 h (none found in the 38 real batches). Synthetic batches get exact timestamps from the generator (longest 205 min), so this applies only to the real data |
| A2 | Downtime causes are labelled correctly | Only source we have | The check (8018 = 8018 min for n = 236; 1388 = 1388 for the 38 real) proves every minute has a cause, not that the cause is right. Synthetic batches copy real labels, so a wrong real label is copied too. Pareto ranking could shift |
| A3 | Batch 422148's date (2024-09-03) is a logging slip | It starts right after 422147 on 2024-09-02 | Affects only date-based splits, not minute totals |
| A4 | Process owner is the line supervisor | Dataset names operators only | Who the proposal is addressed to |
| A5 | Operator differences are "linked to", not "caused by" | Real samples are small (8 to 11 batches each). In synthetic data, operators are assigned by a rule (handover every 4 batches) and downtime is copied by product, not by operator | We would wrongly blame a person. Combined operator splits (55 to 63 batches each) look bigger, but the synthetic part adds no real evidence about people |
| A6 | "Machine adjustment" is tagged as operator error in the source | Dataset's own label | It could be machine wear or missed servicing instead. If so, people-linked downtime drops from 4046 to 2237 of 8018 min (n = 236; real only: 776 to 444 of 1388). We show both splits |
| A7 | Line has 4 steps: mixing 25%, filling 40%, labeling 20%, packing 15% of min batch time | Typical soda bottling flow | Step-level waits shift; batch totals don't change |
| A8 | Each cause happens in one fixed step (see CAUSE_STEP in combined.py) | Most likely place for each cause | Wrong step gets blamed in the step chart, the map, the map check and the capacity check |
| A9 | Orders are released every 75 min (600 ml) or 110 min (2 L) | Slightly faster than the real median cycle (100 min, n = 38), so a queue forms | Queue wait (synthetic only, median 62 min) gets bigger or smaller |
| A10 | Lost line time costs Rs 100 per minute | Placeholder, no real cost data | All rupee figures scale with it |
| A11 | The line is off on Sundays | Real data has no batches on Sunday 2024-09-01 | Fewer or more working days in the month |
| A12 | Each synthetic batch copies the downtime minutes and causes of one random real batch of the same product (seed 7) | Keeps the synthetic data matched to the real line | Synthetic adds precision, not new truth: the cause mix can only repeat what the 38 real batches show. Patterns by day or operator in synthetic data are made by the generator, not by the line |
| A13 | Real and synthetic batches are analysed as one sample (n = 236) | Project decision (Dec 17 2026), for a full month and tighter ranges | Combined results lean on the 38 real batches. Every chart and table shows the split: 38 observed + 198 synthetic |
- **A14 (Sourced, v2):** Scenario cut % per fix (best / likely / worst). Overlapping fixes multiply on remaining minutes, never add.
  - Operator training 30/20/10: standardized work + basic training cut operating errors 20% (Calderón-Gonzales et al., IJRES 12(3), 2025, doi 10.14445/23497157/IJRES-V12I3P106).
  - Inventory reorder 63/46/30: ABC-XYZ with (Q,R) cut stockouts 45.8% (JUIT 2026, doi 10.56127/juit.v5i1.1236); ABC-VED safety stock cut stockout items 62.66% (Hatyai Academic Journal 2026).
  - Preventive maintenance 48/30/15: plants relying on preventive maintenance had 48.5% lower unplanned downtime than reactive ones (Thomas and Weiss, NIST, IJPHM 2021); planned maintenance cut mechanical-failure downtime 15% in a 4-month pilot (IJRES 2025).
  - Faster changeovers 48/31/20: SMED on bottling lines cut changeover 47.68% (fish sauce, JPR2R 2024), 31% (beverage SME, IJIE 12(3) 2025), 20% (Industria Licorera del Cauca, IEOM 2017).
  - Product sequencing 25/17/10: product grouping cut total setup time 17% (MIT thesis, 2010, hdl 1721.1/63231). Best and worst are our assumption.
  - Costs: preventive-reliant plants spend 81.7% more on direct maintenance but have 51.8% lower fault/failure costs (NIST 2021); carrying cost 10-35% of inventory value a year (APICS Dictionary, 18th ed.). Wage Rs 20,000-25,000 a month is our estimate (legal floor Rs 18,500.81 skilled, Haryana, 9 Apr 2026). Training policy (Assumed): operators are trained in-house at no fee, by a senior operator or supervisor; supervisor and above are trained externally, and that cost varies by post and course, so we do not average it.
  - Limit: studies come from other plants and countries, so these are borrowed estimates, not measurements of this line.
  - **A15 KPI alarm levels (Assumed, mentor approved 19 Dec 2026):** daily thresholds come from our own n = 236 data (38 observed + 198 synthetic, 27 days). Green = at or better than the median day, Red = at or worse than the P90 day, Amber = in between. Overdue batch = cycle time above 133 min (our P90), because the data has no customer due dates. Re-set after 2 months of real plant data.
  - **A16 Effort levels (Assumed):** Low = no new spending, starts within 1 week; Medium = some spending or a new team routine, 2-4 weeks; High = big spending or new systems, over a month. Our estimate, not from plant data.
  - A17 | Idle-wage cost = downtime min x (monthly wage / (26 days x 480 min)) x workers | Assumed | wage Rs 18,500-30,000 slider, default Rs 22,500; wages only, not profit lost



## Labels used in this project
- **Observed**: straight from the 38 real logged batches.
- **Synthetic**: made by generate_synthetic.py, seed 7. Every row says Data type = synthetic.
- **Combined**: observed + synthetic together (n = 236), built by combined.py. Always shown with the split.
- **Estimated**: our calculation or guess (for example, any rupee cost).
- **Hypothesis**: our guess about a cause (5 Whys), to confirm with the line supervisor.