# RPI Official Verification

> 核实日期：2026-12-04
> 状态：`VERIFIED / IMPLEMENTED / SEPARATE_BOOK`

## 官方事实

```text
WS: wss://fstream.binance.com/public
Stream: <symbol>@rpiDepth@500ms
REST snapshot: GET /fapi/v1/rpiDepth?symbol=<symbol>&limit=1000
REST weight: 20
```

官方说明：

- RPI diff book 包含 RPI 订单，推送间隔 500ms；
- 普通 `@depth` 流不包含 RPI；
- RPI REST snapshot 包含非交叉的 RPI 订单数量；
- 当某价格档数量为 0 时，可能是全部成交/撤单，也可能是交叉 RPI 被隐藏；
- `lastUpdateId` 与 diff 的 `U/u/pu` 可用于独立同步。

## 本地实现

- `snapshot.fetch_rpi_depth_snapshot`
- `events.parse_diff_depth(..., is_rpi=True)`
- `run_capture_rpi`
- `ParquetEventStore` 保留 `is_rpi`、`ps/st` 和接收时间

## 本地实测

```text
2026-12-04 BTCUSDT 5s 公共采集
diff_events = 9
live_state = LIVE_VALID
replay_state = LIVE_VALID
live_last_update_id == replay_last_update_id
match = true
```

证据：`data/capture_rpi/`、`reports/g0_rpi.md`

## 边界

```text
RPI 已从“数据流未知”升级为“可采集、可回放”。
这不表示 RPI 特征已有 Alpha，也不表示策略通过。
RPI 仍必须在独立实验中预注册；普通 OBI/OFI 不自动混入 RPI。
```
