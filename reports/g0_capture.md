# G0 Data Quality Report

- capture: `data\capture_g0`
- symbol: `BTCUSDT`
- overall: `PASS`
- snapshot lastUpdateId: `12325011254711`
- diff events: `42`

| gate | status | summary |
|---|---|---|
| G0-A | PASS | {"diffs": 42, "manifest_files": 2, "normalized_diff_count": 42, "normalized_trade_count": 353, "raw": {"raw_connections": ["market", "public"], "raw_lines": 5227, "raw_manifest_present": true, "raw_sha256": "797cf44dd15e35c6609a2740b2750a853c95c7f20511c8b483bd74a2ba90e731", "raw_stream_counts": {"btcusdt@aggTrade": 353, "btcusdt@bookTicker": 4832, "btcusdt@depth@100ms": 42}}, "raw_agg_trade_count": 353, "raw_depth_count": 42} |
| G0-B | PASS | {"digest": "145c2fa028386b0d93b66dfc8b3281830d63a647551b80ae510a806220eefd36", "last_update_id": 12325011889816, "sequence_issues": 0, "state": "LIVE_VALID"} |
| G0-C | PASS | {"monotonic_disorders": 0, "samples": 42, "skew_max_ms": 993.4359, "skew_min_ms": 916.6025, "skew_p50_ms": 917.8965, "skew_p95_ms": 922.795, "skew_p99_ms": 993.4359, "status_note": "local receive skew; not exchange latency", "threshold_p99_ms": 10000.0} |
| G0-D | PASS | {"gaps": 0, "reconnect_success": true, "resync_evidence": "data\\capture_g0\\g0_resync_evidence.json"} |
| G0-E | PASS | {"first_digest": "145c2fa028386b0d93b66dfc8b3281830d63a647551b80ae510a806220eefd36", "same": true, "second_digest": "145c2fa028386b0d93b66dfc8b3281830d63a647551b80ae510a806220eefd36"} |
| G0-F | PASS | {"digest": "db0f180494dd8c41db3d6da6579dba8e34957a0d808cc1847925521c7b3a6a7b", "repeat_digest": "db0f180494dd8c41db3d6da6579dba8e34957a0d808cc1847925521c7b3a6a7b", "vectors": 33} |

> G0-A records archive integrity; G0-C is receive-time skew, not exchange latency.
> G0-D evidence kind=`CONTROLLED_FAULT_INJECTION`; it is a controlled fault injection, not a live exchange disconnect.
