# Scope

| Item | Definition |
|---|---|
| Workflow | One soda bottling line making 600 ml and 2 L drinks |
| Unit of work | One batch |
| Start event | Batch Start Time (line begins the batch) |
| End event | Batch End Time (batch finished, line free for next) |
| Process owner | Line supervisor (assumed; dataset names operators only) |
| Roles | Operator (Mac, Charlie, Dee, Dennis), maintenance (assumed), supervisor (assumed) |
| Decision we support | Which 1-2 fixes give the most extra batches per shift |

## Key terms
- Cycle time = End Time - Start Time (minutes)
- Minimum batch time = ideal time with zero stops (60 min for 600 ml, 98 min for 2 L)
- Wasted time = Cycle time - Minimum batch time
- Downtime = minutes logged against the 12 downtime factors
- Line efficiency = sum of minimum times / sum of actual times