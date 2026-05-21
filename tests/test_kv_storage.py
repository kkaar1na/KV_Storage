import unittest
import time
import os
import tempfile
import shutil
from app.trie_node import TrieNode
from app.access_control import AccessManager
from app.kv_storage import KVStorage
from app.json_handler import load_from_file, save_atomic, insert_key, delete_key_from_trie


class TestTrieNode(unittest.TestCase):
    def setUp(self):
        self.node = TrieNode()

    def test_node_initialization(self):
        self.assertEqual(self.node.children, {})
        self.assertFalse(self.node.is_end)
        self.assertIsNone(self.node.value)
        self.assertEqual(self.node.attributes, {})

    def test_to_dict(self):
        self.node.is_end = True
        self.node.value = "test_value"
        self.node.attributes = {"owner": "user1"}
        child = TrieNode()
        child.is_end = True
        self.node.children['a'] = child

        result = self.node.to_dict()
        self.assertTrue(result["is_end"])
        self.assertEqual(result["value"], "test_value")
        self.assertEqual(result["attributes"], {"owner": "user1"})
        self.assertIn('a', result["children"])

    def test_from_dict(self):
        data = {
            "is_end": True,
            "value": "test_value",
            "attributes": {"owner": "user1"},
            "children": {
                "a": {
                    "is_end": True,
                    "value": "child_value",
                    "attributes": {},
                    "children": {}
                }
            }
        }
        node = TrieNode.from_dict(data)
        self.assertTrue(node.is_end)
        self.assertEqual(node.value, "test_value")
        self.assertEqual(node.attributes, {"owner": "user1"})
        self.assertIn('a', node.children)
        self.assertTrue(node.children['a'].is_end)
        self.assertEqual(node.children['a'].value, "child_value")


class TestAccessManager(unittest.TestCase):
    def setUp(self):
        self.manager = AccessManager()
        self.user = {"name": "alice"}
        self.resource = {
            "owner": "alice",
            "public": False,
            "usage_limit": None,
            "usage_count": 0,
            "expires_at": None
        }

    def test_is_owner_true(self):
        self.assertTrue(self.manager.is_owner(self.user, self.resource))

    def test_is_owner_false(self):
        user = {"name": "bob"}
        self.assertFalse(self.manager.is_owner(user, self.resource))

    def test_is_public_true(self):
        resource = {"public": True}
        self.assertTrue(self.manager.is_public(self.user, resource))

    def test_is_public_false(self):
        resource = {"public": False}
        self.assertFalse(self.manager.is_public(self.user, resource))

    def test_check_limits_expired(self):
        resource = {"expires_at": time.time() - 100}
        self.assertFalse(self.manager.check_limits(resource))

    def test_check_limits_not_expired(self):
        resource = {"expires_at": time.time() + 100}
        self.assertTrue(self.manager.check_limits(resource))

    def test_check_limits_usage_exceeded(self):
        resource = {"usage_limit": 5, "usage_count": 5}
        self.assertFalse(self.manager.check_limits(resource))

    def test_check_limits_usage_not_exceeded(self):
        resource = {"usage_limit": 5, "usage_count": 3}
        self.assertTrue(self.manager.check_limits(resource))

    def test_check_limits_no_limits(self):
        resource = {}
        self.assertTrue(self.manager.check_limits(resource))

    def test_can_access_owner_any_action(self):
        resource = {"owner": "alice", "public": False}
        self.assertTrue(self.manager.can_access(self.user, resource, "delete"))

    def test_can_access_public_read(self):
        user = {"name": "bob"}
        resource = {"owner": "alice", "public": True}
        self.assertTrue(self.manager.can_access(user, resource, "read"))

    def test_can_access_no_match(self):
        user = {"name": "bob"}
        resource = {"owner": "alice", "public": False}
        self.assertFalse(self.manager.can_access(user, resource, "write"))

    def test_can_access_limits_fail(self):
        user = {"name": "alice"}
        resource = {"owner": "alice", "public": False, "expires_at": time.time() - 100}
        self.assertFalse(self.manager.can_access(user, resource, "read"))


class TestJSONHandler(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "test.json")

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_load_from_file_not_exists(self):
        root = load_from_file(self.test_file)
        self.assertIsInstance(root, TrieNode)
        self.assertEqual(root.children, {})

    def test_save_and_load_atomic(self):
        root = TrieNode()
        root.is_end = True
        root.value = "test"
        root.attributes = {"owner": "user"}

        save_atomic(root, self.test_file)
        self.assertTrue(os.path.exists(self.test_file))

        loaded = load_from_file(self.test_file)
        self.assertTrue(loaded.is_end)
        self.assertEqual(loaded.value, "test")
        self.assertEqual(loaded.attributes, {"owner": "user"})

    def test_save_atomic_creates_directory(self):
        nested_path = os.path.join(self.temp_dir, "nested", "deep", "test.json")
        root = TrieNode()
        save_atomic(root, nested_path)
        self.assertTrue(os.path.exists(nested_path))

    def test_load_from_file_corrupted(self):
        with open(self.test_file, 'wb') as f:
            f.write(b"invalid compressed data")

        root = load_from_file(self.test_file)
        self.assertIsInstance(root, TrieNode)

    def test_insert_key(self):
        root = TrieNode()
        insert_key(root, "cat", "animal", {"owner": "user"})

        node = root
        for char in "cat":
            node = node.children[char]
        self.assertTrue(node.is_end)
        self.assertEqual(node.value, "animal")
        self.assertEqual(node.attributes, {"owner": "user"})

    def test_insert_key_multiple(self):
        root = TrieNode()
        insert_key(root, "cat", "animal", {"owner": "user1"})
        insert_key(root, "car", "vehicle", {"owner": "user2"})

        node = root
        for char in "cat":
            node = node.children[char]
        self.assertEqual(node.value, "animal")

        node = root
        for char in "car":
            node = node.children[char]
        self.assertEqual(node.value, "vehicle")

    def test_delete_key_from_trie(self):
        root = TrieNode()
        insert_key(root, "test_key", "value", {})

        node = root
        for char in "test_key":
            node = node.children[char]
        self.assertTrue(node.is_end)

        result = delete_key_from_trie(root, "test_key")
        self.assertTrue(result)

        node = root
        for char in "test_key":
            if char not in node.children:
                break
            node = node.children[char]
        self.assertFalse(node.is_end)


class TestKVStorage(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "storage.json")
        self.storage = KVStorage(self.test_file)
        self.user = {"name": "alice"}

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_set_and_get_val(self):
        result = self.storage.set_val("key1", "value1", self.user, public=True)
        self.assertEqual(result, "успешно сохранено")

        value = self.storage.get_val("key1", self.user)
        self.assertEqual(value, "value1")

    def test_get_nonexistent_key(self):
        result = self.storage.get_val("nonexistent", self.user)
        self.assertEqual(result, "ключ не найден")

    def test_get_private_key_other_user(self):
        self.storage.set_val("private_key", "secret", self.user, public=False)
        other_user = {"name": "bob"}

        result = self.storage.get_val("private_key", other_user)
        self.assertEqual(result, "ошибка: доступ запрещён или лимит исчерпан")

    def test_delete_key_as_owner(self):
        self.storage.set_val("delete_me", "value", self.user)
        result = self.storage.delete_key("delete_me", self.user)
        self.assertIn("успешно удалён", result)

        value = self.storage.get_val("delete_me", self.user)
        self.assertEqual(value, "ключ не найден")

    def test_delete_key_not_owner(self):
        self.storage.set_val("my_key", "value", self.user)
        other_user = {"name": "bob"}

        result = self.storage.delete_key("my_key", other_user)
        self.assertEqual(result, "ошибка: доступ запрещён (только владелец)")

    def test_delete_nonexistent_key(self):
        result = self.storage.delete_key("nonexistent", self.user)
        self.assertEqual(result, "ключ не найден")

    def test_usage_limit(self):
        self.storage.set_val("limited", "secret", self.user, usage_limit=2)

        for i in range(2):
            value = self.storage.get_val("limited", self.user)
            self.assertEqual(value, "secret")

        value = self.storage.get_val("limited", self.user)
        self.assertEqual(value, "ошибка: доступ запрещён или лимит исчерпан")

    def test_ttl_expiration(self):
        self.storage.set_val("temp", "data", self.user, ttl_seconds=0.5)
        self.assertEqual(self.storage.get_val("temp", self.user), "data")

        time.sleep(0.6)
        value = self.storage.get_val("temp", self.user)
        self.assertEqual(value, "ошибка: доступ запрещён или лимит исчерпан")

    def test_persistence_between_instances(self):
        self.storage.set_val("persist", "data", self.user)

        new_storage = KVStorage(self.test_file)
        value = new_storage.get_val("persist", self.user)
        self.assertEqual(value, "data")


class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "integration.json")
        self.storage = KVStorage(self.test_file)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_complete_workflow(self):
        user = {"name": "alice"}

        result = self.storage.set_val("document", "content", user, public=True, usage_limit=3)
        self.assertEqual(result, "успешно сохранено")

        for _ in range(3):
            value = self.storage.get_val("document", user)
            self.assertEqual(value, "content")

        value = self.storage.get_val("document", user)
        self.assertEqual(value, "ошибка: доступ запрещён или лимит исчерпан")

        result = self.storage.delete_key("document", user)
        self.assertIn("успешно удалён", result)

        value = self.storage.get_val("document", user)
        self.assertEqual(value, "ключ не найден")

    def test_multiple_users(self):
        alice = {"name": "alice"}
        bob = {"name": "bob"}

        self.storage.set_val("shared", "public_data", alice, public=True, usage_limit=2)
        self.storage.set_val("private_alice", "secret", alice, public=False)

        value = self.storage.get_val("shared", bob)
        self.assertEqual(value, "public_data")

        value = self.storage.get_val("private_alice", bob)
        self.assertEqual(value, "ошибка: доступ запрещён или лимит исчерпан")

        result = self.storage.delete_key("private_alice", alice)
        self.assertIn("успешно удалён", result)

    def test_trie_path_scenarios(self):
        user = {"name": "alice"}

        self.storage.set_val("cat", "animal", user)
        self.storage.set_val("catapult", "weapon", user)

        self.assertEqual(self.storage.get_val("cat", user), "animal")
        self.assertEqual(self.storage.get_val("catapult", user), "weapon")
        self.assertEqual(self.storage.get_val("ca", user), "ключ не найден")


if __name__ == "__main__":
    unittest.main()