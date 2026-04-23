import pytest
from json_handler import pack_value, unpack_value

def test_primitive_types():
    for val in ["hello", 123, 45.6, True, None]:
        packed = pack_value(val)
        assert unpack_value(packed) == val

def test_complex_structures():
    data = {
        "users": [
            {"id": 1, "roles": ["admin", "staff"]},
            {"id": 2, "roles": ["guest"]}
        ],
        "active": False
    }
    packed = pack_value(data)
    assert unpack_value(packed) == data

def test_cyrillic_encoding():
    text = "строка с UTF-8"
    packed = pack_value(text)
    assert unpack_value(packed) == text