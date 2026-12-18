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
- **A14 (Assumed):** Scenario cut % per fix (best / likely / worst): operator training 40/25/10, inventory reorder 70/50/30, preventive maintenance 50/30/15, faster changeovers 60/40/20, product sequencing 50/30/10. Our estimates, not measured; to confirm with mentor (doubt session, Dec 19 2026). Overlapping fixes multiply on remaining minutes, never add.

## Labels used in this project
- **Observed**: straight from the 38 real logged batches.
- **Synthetic**: made by generate_synthetic.py, seed 7. Every row says Data type = synthetic.
- **Combined**: observed + synthetic together (n = 236), built by combined.py. Always shown with the split.
- **Estimated**: our calculation or guess (for example, any rupee cost).
- **Hypothesis**: our guess about a cause (5 Whys), to confirm with the line supervisor.