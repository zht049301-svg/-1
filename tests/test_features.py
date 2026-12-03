from baq_hft.features import microprice, obi, ofi, tbi


def test_tbi() -> None:
    assert tbi(2, 1) > 0
    assert tbi(1, 2) < 0
    assert tbi(0, 0) == 0


def test_obi_and_microprice() -> None:
    assert obi(10, 5) > 0
    assert microprice(100, 10, 102, 10) == 101


def test_ofi_signs() -> None:
    assert ofi(100, 1, 100, 2, 101, 1, 101, 1) > 0
    assert ofi(100, 1, 100, 1, 101, 1, 101, 2) < 0
