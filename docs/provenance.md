# Data provenance

| Field | Value |
|---|---|
| Source | Maven Analytics "Manufacturing Downtime" dataset (official zip) |
| Download | `python get_data.py` (URL inside the script) |
| Licence | Public domain |
| Period | 2024-08-29 to 2024-09-03 |
| Sample | 38 batches, 4 operators, 6 products, 12 downtime factors |
| Type | Observed: logged start/end times and logged downtime minutes (not estimated) |
| Raw files | `raw/Manufacturing_Line_Productivity.xlsx` (untouched) + 4 CSVs made from its sheets |

## Data issues found
1. An earlier copy found on GitHub had only 31 batches. The 7 missing ones are batches 422137-422143, all RB-600 Root Beer on 2024-09-02. We switched to the official source.
2. Batch 422148 has Date 2024-09-03 but starts at 22:55, right after batch 422147 on 2024-09-02. Date may be logged wrong. Kept as is; it does not change any minute totals.
3. Some End Time cells carry a stray date `1900-01-01`. We keep only the clock part.

## Cleaning steps (done in analyze.py, raw files never edited)
1. Keep only the clock part of Start/End Time.
2. If end is earlier than start, the batch ran past midnight: add 1 day.
3. Blank downtime cells = 0 minutes.

## Validation check
Total wasted minutes (actual - minimum) = total logged downtime = 1388 min. CHECK PASSED (n = 38 batches).

## Limits
- Only 6 days of data; small sample, so we report median and P90 and avoid strong claims.
- No queue or arrival data; one line, so "waiting" = downtime inside a batch.
- No cost data; any rupee figures are our assumption and labelled as such.