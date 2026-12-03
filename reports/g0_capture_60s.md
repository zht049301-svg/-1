# G0 Data Quality Report

- capture: `data\capture_60s`
- symbol: `BTCUSDT`
- overall: `PASS`
- snapshot lastUpdateId: `12325106206827`
- diff events: `578`

| gate | status | summary |
|---|---|---|
| G0-A | PASS | {"diffs": 578, "manifest_files": 2, "normalized_diff_count": 578, "normalized_trade_count": 35452, "raw": {"raw_connections": ["market", "public"], "raw_lines": 195819, "raw_manifest_present": true, "raw_sha256": "1a07fbdb654e268e3ace7b7c9097aa321bfcd5fba3c8025e764f090666f7e240", "raw_stream_counts": {"btcusdt@aggTrade": 35452, "btcusdt@bookTicker": 159789, "btcusdt@depth@100ms": 578}}, "raw_agg_trade_count": 35452, "raw_depth_count": 578} |
| G0-B | PASS | {"digest": "63095d15f331fe823c3e7142ddefc5544b3e28a346ecf5dc692160520d13701b", "last_update_id": 12325125984590, "sequence_issues": 0, "state": "LIVE_VALID"} |
| G0-C | PASS | {"monotonic_disorders": 0, "samples": 578, "skew_max_ms": 2008.3669, "skew_min_ms": 923.9611, "skew_p50_ms": 967.8124, "skew_p95_ms": 1702.4491, "skew_p99_ms": 1944.4723, "status_note": "local receive skew; not exchange latency", "threshold_p99_ms": 10000.0} |
| G0-D | PASS | {"gaps": 0, "reconnect_success": true, "resync_evidence": "data\\capture_60s\\g0_resync_evidence.json"} |
| G0-E | PASS | {"first_digest": "63095d15f331fe823c3e7142ddefc5544b3e28a346ecf5dc692160520d13701b", "same": true, "second_digest": "63095d15f331fe823c3e7142ddefc5544b3e28a346ecf5dc692160520d13701b"} |
| G0-F | PASS | {"digest": "2003af8d9ada6f34685d939fb74f856a8d06f0aa95da2356731c50881735994d", "repeat_digest": "2003af8d9ada6f34685d939fb74f856a8d06f0aa95da2356731c50881735994d", "vectors": 570} |

> G0-A records archive integrity; G0-C is receive-time skew, not exchange latency.
> G0-D evidence kind=`CONTROLLED_FAULT_INJECTION`; it is a controlled fault injection, not a live exchange disconnect.
