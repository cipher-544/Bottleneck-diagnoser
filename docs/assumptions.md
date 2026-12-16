# Assumptions and definitions

Each line: what we assume, why, and what would break if it is wrong.

| # | Assumption | Why we think so | If wrong |
|---|---|---|---|
| A1 | Each batch takes under 24 hours, so the midnight fix adds at most 1 day | Longest batch is 205 min | A batch over 24 h would be undercounted by a day |
| A2 | Downtime causes are labelled correctly | Only source we have | The check (1388 = 1388) proves every minute has a cause, not that the cause is right. Pareto ranking could shift |
| A3 | Batch 422148's date (2024-09-03) is a logging slip | It starts right after 422147 on 2024-09-02 | Affects only date-based splits, not minute totals |
| A4 | Process owner is the line supervisor | Dataset names operators only | Who the proposal is addressed to |
| A5 | Operator differences are "linked to", not "caused by" | Small samples (8-11 batches each) and different product mix | We would wrongly blame a person |
| A6 | "Machine adjustment" is tagged as operator error in the source | Dataset's own label | It could be machine wear or missed servicing instead. If so, people-linked downtime drops from 776 to 444 min (n = 38). We show both splits |

## Labels used in this project
- **Observed**: straight from the logged data.
- **Estimated**: our calculation or guess (e.g. any rupee cost).
- **Synthetic**: made-up data. None used so far.
