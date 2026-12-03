# Local Performance Benchmark

- events: 3000

| layer | p50 ns | p95 ns | p99 ns | p99.9 ns | throughput/s |
|---|---:|---:|---:|---:|---:|
| parse | 2900 | 3100 | 4200 | 13300 | 170158 |
| book_update | 700 | 800 | 900 | 3800 | 1345412 |
| feature_update | 10100 | 10300 | 13600 | 18200 | 98490 |
| replay_batch | 179200 | 180800 | 180800 | 180800 | 5564 |

> Local measurements only; no claim about network or exchange latency.

## Coverage

| item | status |
|---|---|
| single_message_parse | MEASURED |
| throughput | MEASURED |
| dual_connection_total | NOT_MEASURED |
| book_update | MEASURED |
| feature_compute | MEASURED |
| write | MEASURED |
| cpu | MEASURED |
| memory_peak | MEASURED |
| disk_write | MEASURED |
| replay_speed | MEASURED |
| long_run_stability | MEASURED |
| reconnect_time | CONTROLLED_ONLY |
