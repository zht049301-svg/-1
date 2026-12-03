# Zero-Edge Leverage Sweep

- initial equity: 50.00U
- trades/trial: 50
- gross mean: 0.0 bps (ASSUMED)
- sigma: 8.5035 bps
- round-trip cost: 20.0194 bps

| leverage | median terminal U | p05 U | ruin probability | median max DD |
|---:|---:|---:|---:|---:|
| 0x | 50.00 | 50.00 | 0.0% | 0.0% |
| 1x | 45.23 | 44.77 | 0.0% | 9.5% |
| 2x | 40.91 | 40.07 | 0.0% | 18.2% |
| 3x | 36.99 | 35.86 | 0.0% | 26.0% |
| 5x | 30.22 | 28.69 | 0.0% | 39.6% |
| 10x | 18.15 | 16.34 | 0.0% | 63.7% |
| 20x | 6.45 | 5.18 | 2.9% | 87.1% |

> Zero-edge model, not a market forecast or live trading permission.
> Any positive leverage on a negative-expectancy strategy magnifies expected loss.
