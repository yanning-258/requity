import requity


def test_requity_entrypoint_is_callable() -> None:
    assert callable(requity.main)
