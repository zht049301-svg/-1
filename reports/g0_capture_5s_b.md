# G0 Data Quality Report

- capture: `data\capture_5s_b`
- symbol: `BTCUSDT`
- overall: `FAIL`
- snapshot lastUpdateId: `12324915450321`
- diff events: `41`

| gate | status | summary |
|---|---|---|
| G0-A | PASS | {"diffs": 41, "manifest_files": 1, "raw": {}} |
| G0-B | PASS | {"digest": "3a73dc60a43f6c1713f629f399b2a204f156f97d120c308e31b03128d31f9d02", "last_update_id": 12324915999142, "sequence_issues": 0, "state": "LIVE_VALID"} |
| G0-C | UNKNOWN | {"samples": 0} reasons=receive timestamps absent; G0-C not measured |
| G0-D | PASS | {"gaps": 0, "resync_evidence": "not present in stored capture"} |
| G0-E | PASS | {"first_digest": "3a73dc60a43f6c1713f629f399b2a204f156f97d120c308e31b03128d31f9d02", "same": true, "second_digest": "3a73dc60a43f6c1713f629f399b2a204f156f97d120c308e31b03128d31f9d02"} |
| G0-F | PASS | {"digest": "cd6058de1a93f875706ea5e3730d494feb421c8720aa850c53acb6145ae51a90", "repeat_digest": "cd6058de1a93f875706ea5e3730d494feb421c8720aa850c53acb6145ae51a90", "vectors": 33} |

> G0-A records archive integrity; G0-C is receive-time skew, not exchange latency.
> A controlled fault-injection run is still required for reconnect/resync evidence.
