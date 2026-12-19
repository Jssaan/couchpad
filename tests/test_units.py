import sys

import pytest

from couchpad import config


def test_config_defaults_filled():
    cfg = config.load()
    for k in config.DEFAULTS:
        assert k in cfg
    assert config.port() == cfg["port"]


@pytest.mark.skipif(sys.platform != "win32", reason="SendInput es de Windows")
def test_remote_input_validation():
    from couchpad.winapi import remote_input as ri
    assert len(ri.build([["a", 10, 10], ["c", "left"], ["k", "ctrl+c"], ["t", "hola"]])) > 0
    for bad in (["x"], ["c", "pie"], ["k", "ctrl+alt+shift+win+q"], "nada"):
        with pytest.raises(ValueError):
            ri.build([bad] if isinstance(bad, list) else bad)
