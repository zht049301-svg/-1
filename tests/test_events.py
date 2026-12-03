from baq_hft.events import parse_agg_trade, parse_diff_depth


def test_parse_diff_depth() -> None:
    event = parse_diff_depth(
        {
            "s": "BTCUSDT",
            "E": 1,
            "T": 2,
            "U": 10,
            "u": 12,
            "pu": 9,
            "b": [["100", "1"]],
            "a": [["101", "2"]],
        }
    )
    assert event.U == 10 and event.u == 12
    assert event.bids == ((100.0, 1.0),)


def test_parse_agg_trade_q_nq() -> None:
    event = parse_agg_trade(
        {
            "s": "BTCUSDT",
            "E": 1,
            "T": 2,
            "a": 3,
            "p": "100",
            "q": "2",
            "nq": "1.5",
            "f": 4,
            "l": 5,
            "m": False,
        }
    )
    assert event.q == 2.0 and event.nq == 1.5
    assert event.m is False
