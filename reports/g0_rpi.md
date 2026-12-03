# G0 Data Quality Report

- capture: `data\capture_rpi`
- symbol: `BTCUSDT`
- overall: `PASS`
- snapshot lastUpdateId: `12325023009950`
- diff events: `9`

| gate | status | summary |
|---|---|---|
| G0-A | PASS | {"diffs": 9, "manifest_files": 1, "normalized_diff_count": 9, "normalized_trade_count": 0, "raw": {"raw_connections": ["public"], "raw_lines": 9, "raw_manifest_present": true, "raw_sha256": "8a71b7ae5da0b3d32d1f11a2517f989d5c7f0508a40ca9b7cb0d40daea58a124", "raw_stream_counts": {"btcusdt@rpiDepth@500ms": 9}}, "raw_agg_trade_count": 0, "raw_depth_count": 9} |
| G0-B | PASS | {"digest": "45e1b0302b4ebe0ebf15fcfbc08a4f64fec42b423a331a9a22a35ba4260d76d9", "last_update_id": 12325023646673, "sequence_issues": 0, "state": "LIVE_VALID"} |
| G0-C | PASS | {"monotonic_disorders": 0, "samples": 9, "skew_max_ms": 932.9425, "skew_min_ms": 921.2752, "skew_p50_ms": 926.1515, "skew_p95_ms": 932.9425, "skew_p99_ms": 932.9425, "status_note": "local receive skew; not exchange latency", "threshold_p99_ms": 10000.0} |
| G0-D | PASS | {"gaps": 0, "reconnect_success": true, "resync_evidence": "data\\capture_rpi\\g0_resync_evidence.json"} |
| G0-E | PASS | {"first_digest": "45e1b0302b4ebe0ebf15fcfbc08a4f64fec42b423a331a9a22a35ba4260d76d9", "same": true, "second_digest": "45e1b0302b4ebe0ebf15fcfbc08a4f64fec42b423a331a9a22a35ba4260d76d9"} |
| G0-F | PASS | {"digest": "e455b3f55b074aa2467a8477acadc8113809f5b89b7ccc2559bbc92f89c9a585", "repeat_digest": "e455b3f55b074aa2467a8477acadc8113809f5b89b7ccc2559bbc92f89c9a585", "vectors": 7} |

> G0-A records archive integrity; G0-C is receive-time skew, not exchange latency.
> G0-D evidence kind=`CONTROLLED_FAULT_INJECTION`; it is a controlled fault injection, not a live exchange disconnect.
