import pytest
from kv_storage import KVStorage
from json_handler import pack_value, unpack_value


@pytest.fixture
def storage_session(tmp_path):
    db_file = tmp_path / "test_storage.json"
    return KVStorage(str(db_file))


def test_pack_unpack_consistency():
    original_data = {"key": "значение", "number": 42, "list": [1, 2, 3]}
    packed = pack_value(original_data)
    assert isinstance(packed, str)
    assert unpack_value(packed) == original_data


def test_set_and_get(storage_session):
    storage_session.set("test_key", "test_value")
    assert storage_session.get("test_key") == "test_value"


def test_get_non_existent_key(storage_session):
    assert storage_session.get("unknown") is None


def test_set_many_functionality(storage_session):
    data_to_set = ["user1", "admin", "user2", "guest"]
    storage_session.set_many(data_to_set)

    assert storage_session.get("user1") == "admin"
    assert storage_session.get("user2") == "guest"
    assert storage_session.info() == 2


def test_get_many_filtering(storage_session):
    storage_session.set_many(["a", "1", "b", "2", "c", "3"])
    result = storage_session.get_many(["a", "c", "non_existent"])

    assert result == {"a": "1", "c": "3"}
    assert "b" not in result


def test_delete_key(storage_session):
    storage_session.set("temp", "data")
    assert storage_session.delete("temp") is True
    assert storage_session.get("temp") is None
    assert storage_session.delete("temp") is False