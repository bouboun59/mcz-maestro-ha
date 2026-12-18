import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "mcz_maestro/rootfs/app"))
import pytest  # noqa: E402
from mcz_maestro.config import Config  # noqa: E402


def _cfg(**kw):
    c = Config(mqtt_host="localhost", **kw)
    c.validate()
    return c


def test_mqtt_protocol_defaults_to_5():
    assert _cfg().mqtt_protocol == "5"


@pytest.mark.parametrize("raw,expected", [("5", "5"), ("5.0", "5"), ("v5", "5"),
                                          ("3.1.1", "3.1.1"), ("311", "3.1.1")])
def test_mqtt_protocol_normalized(raw, expected):
    assert _cfg(mqtt_protocol=raw).mqtt_protocol == expected


def test_mqtt_protocol_invalid():
    with pytest.raises(ValueError):
        _cfg(mqtt_protocol="4")
