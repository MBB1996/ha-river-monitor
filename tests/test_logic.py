"""Unit tests runnable without Home Assistant."""
import importlib.util
from pathlib import Path

import pytest

path = Path(__file__).resolve().parents[1] / "custom_components/ha_integration_template/logic.py"
spec = importlib.util.spec_from_file_location("reference_logic", path)
assert spec and spec.loader
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)


@pytest.mark.parametrize(("value", "expected"), [("12.5",12.5), ("-2",-2.0), (0,0.0), ("unknown",None), ("unavailable",None), (None,None), ("NaN",None), ("inf",None), (True,None), ("",None)])
def test_parse_numeric(value, expected):
    assert logic.parse_numeric(value) == expected
