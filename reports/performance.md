# Local Performance Benchmark

- events: 3000

| layer | p50 ns | p95 ns | p99 ns | p99.9 ns | throughput/s |
|---|---:|---:|---:|---:|---:|
| parse | 2800 | 4600 | 5500 | 11000 | 160939 |
| book_update | 700 | 1000 | 1300 | 3200 | 1338449 |
| feature_update | 10100 | 14800 | 16900 | 19800 | 94194 |
| replay_batch | 179900 | 181600 | 181600 | 181600 | 5549 |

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
| cpu | NOT_MEASURED |
| memory_peak | MEASURED |
| disk_write | MEASURED |
| replay_speed | MEASURED |
| long_run_stability | NOT_MEASURED |
| reconnect_time | CONTROLLED_ONLY |
