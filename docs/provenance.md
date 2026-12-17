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
2. Batch 422148 (CO-2L, Mac) has Date 2024-09-03 but starts at 22:55, right after batch 422147 ends at 22:55 on 2024-09-02. The Date is probably mislogged (see A3). We keep it as logged; the Date does not change any minute totals.
3. One End Time cell (batch 422148) carri   es Excel's next-day marker `1900-01-01 01:05:00`. Excel writes this when the clock passes midnight: 1900-01-01 = +1 day, 1900-01-02 = +2. We read the day count from the marker, so 422148 = 22:55 to 01:05 = 130 min.

## Cleaning steps (done in analyze.py, raw files never edited)
1. Keep only the clock part of Start/End Time.
2. 2. Next-day end times: if End Time has Excel's marker (1900-01-01 = +1 day, 1900-01-02 = +2), add that many days. If there is no marker but end is earlier than start, add 1 day. Any batch over 24h is printed as a warning (none found, n = 38).
3. Blank downtime cells = 0 minutes.

## Validation check
Total wasted minutes (actual - minimum) = total logged downtime = 1388 min. CHECK PASSED (n = 38 batches).

## Limits
- Only 6 days of data; small sample, so we report median and P90 and avoid strong claims.
- No queue or arrival data; one line, so "waiting" = downtime inside a batch.
- No cost data; any rupee figures are our assumption and labelled as such.
- Waiting and cost come only from synthetic data (generate_synthetic.py), never from the observed 38 batches.