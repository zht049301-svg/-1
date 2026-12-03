# Zero-Edge Leverage Sweep

- initial equity: 50.00U
- trades/trial: 50
- gross mean: 0.0 bps (ASSUMED)
- sigma: 8.5035 bps
- round-trip cost: 0.0000 bps

| leverage | median terminal U | p05 U | ruin probability | median max DD |
|---:|---:|---:|---:|---:|
| 0x | 50.00 | 50.00 | 0.0% | 0.0% |
| 1x | 50.00 | 49.49 | 0.0% | 0.6% |
| 2x | 49.99 | 48.98 | 0.0% | 1.2% |
| 3x | 49.99 | 48.47 | 0.0% | 1.8% |
| 5x | 49.97 | 47.47 | 0.0% | 2.9% |
| 10x | 49.89 | 45.03 | 0.0% | 5.8% |
| 20x | 49.59 | 40.37 | 0.0% | 11.5% |

> Zero-edge model, not a market forecast or live trading permission.
> Any positive leverage on a negative-expectancy strategy magnifies expected loss.
