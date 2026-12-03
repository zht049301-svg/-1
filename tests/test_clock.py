from baq_hft.clock import EventClock


def test_clock_valid() -> None:
    clock = EventClock(
        exchange_event_ms=1,
        recv_wall_ns=10,
        recv_mono_ns=11,
        process_mono_ns=12,
    )
    assert clock.process_mono_ns == 12


def test_clock_rejects_backwards_process() -> None:
    try:
        EventClock(1, 10, 11, process_mono_ns=9)
    except ValueError:
        pass
    else:
        raise AssertionError("process before receive must fail")
