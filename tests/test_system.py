import unittest
import json
import os
import tempfile
import shutil
from unittest.mock import patch, MagicMock

from app.trie_node import TrieNode
from app.json_handler import (
    load_from_file, save_atomic, insert_key,
    delete_key_from_trie, find_by_prefix
)
import server
import main
import config


class TestTrieAndJsonHandler(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.file_path = os.path.join(self.test_dir, "test_db.json")

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_load_from_file_not_exists(self):
        node = load_from_file("non_existent_file.json")
        self.assertIsInstance(node, TrieNode)
        self.assertFalse(node.is_end)

    def test_load_from_file_empty(self):
        with open(self.file_path, 'wb') as f:
            f.write(b"")
        node = load_from_file(self.file_path)
        self.assertFalse(node.is_end)

    def test_load_from_file_corrupt(self):
        with open(self.file_path, 'wb') as f:
            f.write(b"corrupt non-zlib data")
        node = load_from_file(self.file_path)
        self.assertFalse(node.is_end)

    def test_save_and_load_lifecycle(self):
        root = TrieNode()
        insert_key(root, "test", "value", {"owner": "user"})
        save_atomic(root, self.file_path)

        loaded = load_from_file(self.file_path)
        res = find_by_prefix(loaded, "test")
        self.assertIn("test", res)
        self.assertEqual(res["test"]["value"], "value")

    def test_delete_key_not_found(self):
        root = TrieNode()
        self.assertFalse(delete_key_from_trie(root, "unknown"))

    def test_delete_key_not_end(self):
        root = TrieNode()
        insert_key(root, "abc", "val", {})
        self.assertFalse(delete_key_from_trie(root, "ab"))


class TestServerModule(unittest.TestCase):

    def setUp(self):
        self.mock_socket = MagicMock()
        self.mock_storage = MagicMock()

    def test_handle_client_empty_data(self):
        self.mock_socket.recv.return_value = b""
        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )
        self.mock_socket.sendall.assert_not_called()

    def test_handle_client_unknown_command(self):
        req = {"command": "INVALID_CMD", "user": {"name": "test_user"}}
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')

        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )

        self.mock_socket.sendall.assert_called_once()
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response, {"result": config.ERROR_UNKNOWN_COMMAND})

    def test_handle_client_set_command(self):
        req = {
            "command": config.CMD_SET,
            "key": "test_key",
            "value": "test_val",
            "user": {"name": "alice"},
            "public": True
        }
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')
        self.mock_storage.set_val.return_value = "успешно сохранено"

        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )

        self.mock_storage.set_val.assert_called_with(
            "test_key", "test_val", {"name": "alice"}, True, None, None
        )
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response, {"result": "успешно сохранено"})

    def test_handle_client_get_command(self):
        req = {
            "command": config.CMD_GET,
            "key": "my_key",
            "user": {"name": "bob"}
        }
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')
        self.mock_storage.get_val.return_value = "my_value"

        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )

        self.mock_storage.get_val.assert_called_with(
            "my_key", {"name": "bob"}
        )
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response, {"result": "my_value"})

    def test_handle_client_delete_command(self):
        req = {
            "command": config.CMD_DELETE,
            "key": "my_key",
            "user": {"name": "bob"}
        }
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')
        self.mock_storage.delete_key.return_value = "удалено"

        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )

        self.mock_storage.delete_key.assert_called_with(
            "my_key", {"name": "bob"}
        )
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response, {"result": "удалено"})

    def test_handle_client_list_command(self):
        req = {
            "command": config.CMD_LIST,
            "key": "prefix",
            "user": {"name": "bob"}
        }
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')
        self.mock_storage.list_by_prefix.return_value = {"k": "v"}

        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )

        self.mock_storage.list_by_prefix.assert_called_with(
            "prefix", {"name": "bob"}
        )
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response, {"result": {"k": "v"}})

    def test_handle_client_exception(self):
        self.mock_socket.recv.side_effect = Exception("error")
        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )
        response = json.loads(
            self.mock_socket.sendall.call_args[0][0].decode('utf-8')
        )
        self.assertEqual(response.get("result"), config.ERROR_INTERNAL)

    def test_handle_client_send_exception_handling(self):
        req = {"command": "INVALID_CMD"}
        self.mock_socket.recv.return_value = json.dumps(req).encode('utf-8')
        self.mock_socket.sendall.side_effect = [Exception("send error"), None]
        server.handle_client(
            self.mock_socket, ('127.0.0.1', 12345), self.mock_storage
        )
        self.assertEqual(self.mock_socket.sendall.call_count, 2)

    @patch('server.socket.socket')
    @patch('builtins.input', return_value='')
    def test_start_server_default_db(self, mock_input, mock_socket_cls):
        with patch('server.KVStorage') as mock_storage_cls:
            mock_server_instance = MagicMock()
            mock_socket_cls.return_value = mock_server_instance
            mock_server_instance.accept.side_effect = KeyboardInterrupt()

            try:
                server.start_server()
            except KeyboardInterrupt:
                pass

            mock_storage_cls.assert_called_once()
            self.assertTrue(
                mock_storage_cls.call_args[0][0].endswith("default.json")
            )

    @patch('server.socket.socket')
    @patch('builtins.input', return_value='custom_db')
    @patch('server.threading.Thread')
    def test_start_server_client_loop(self, mock_thread, mock_input,
                                      mock_socket_cls):
        with patch('server.KVStorage'):
            mock_server_instance = MagicMock()
            mock_socket_cls.return_value = mock_server_instance

            mock_conn = MagicMock()
            mock_server_instance.accept.side_effect = [
                (mock_conn, ('127.0.0.1', 54321)),
                KeyboardInterrupt()
            ]

            try:
                server.start_server()
            except KeyboardInterrupt:
                pass

            mock_thread.assert_called_once()
            mock_thread.return_value.start.assert_called_once()


class TestKVStorageCoverage(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.file_path = os.path.join(self.test_dir, "kv_cover.json")
        with patch('config.ERROR_KEY_NOT_FOUND', "ключ не найден"):
            from app.kv_storage import KVStorage
            self.storage = KVStorage(self.file_path)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_get_val_key_not_found(self):
        res = self.storage.get_val("missing", {"name": "user"})
        self.assertEqual(res, "ключ не найден")

    def test_get_val_key_intermediate_not_end(self):
        self.storage.set_val("abc", "val", {"name": "alice"}, public=True)
        res = self.storage.get_val("ab", {"name": "alice"})
        self.assertEqual(res, "ключ не найден")

    def test_get_val_access_denied(self):
        self.storage.set_val(
            "k", "v", {"name": "alice"}, public=False, usage_limit=1
        )
        res = self.storage.get_val("k", {"name": "bob"})
        self.assertEqual(res, "ошибка: доступ запрещён или лимит исчерпан")

    def test_delete_key_not_found(self):
        res = self.storage.delete_key("missing", {"name": "user"})
        self.assertEqual(res, "ключ не найден")

    def test_delete_key_intermediate_not_end(self):
        self.storage.set_val("abc", "val", {"name": "alice"}, public=True)
        res = self.storage.delete_key("ab", {"name": "alice"})
        self.assertEqual(res, "ключ не найден")

    def test_delete_key_owner_only(self):
        self.storage.set_val("k", "v", {"name": "alice"}, public=True)
        res = self.storage.delete_key("k", {"name": "bob"})
        self.assertEqual(res, "ошибка: доступ запрещён (только владелец)")

    def test_list_by_prefix_with_limits_and_expiry(self):
        self.storage.set_val(
            "pref_1", "v1", {"name": "alice"},
            public=True, usage_limit=1
        )
        self.storage.set_val(
            "pref_2", "v2", {"name": "alice"},
            public=True, ttl_seconds=-10
        )
        res = self.storage.list_by_prefix("pref", {"name": "bob"})
        self.assertIn("pref_1", res)
        self.assertNotIn("pref_2", res)


class TestMainModule(unittest.TestCase):

    def test_recv_all_full(self):
        mock_sock = MagicMock()
        mock_sock.recv.side_effect = [b"chunk1", b"ch2", b""]
        result = main.recv_all(mock_sock, buffer_size=6)
        self.assertEqual(result, b"chunk1ch2")

    @patch('main.socket.create_connection')
    def test_send_request_success(self, mock_connect):
        mock_sock = MagicMock()
        mock_connect.return_value.__enter__.return_value = mock_sock

        server_response = json.dumps({"result": "success"}).encode('utf-8')
        mock_sock.recv.return_value = server_response

        res = main.send_request({"command": "PING"})
        self.assertEqual(res, "success")

    @patch(
        'main.socket.create_connection',
        side_effect=Exception("conn error")
    )
    def test_send_request_failed(self, mock_connect):
        res = main.send_request({"command": "PING"})
        self.assertEqual(res, "ошибка: conn error")

    @patch('main.send_request')
    @patch('builtins.print')
    @patch('argparse.ArgumentParser.parse_args')
    def test_cli_execution_set(self, mock_args, mock_print, mock_send_req):
        mock_args.return_value = MagicMock(
            user="admin", set=["mykey", "myval"], public=True,
            limit=5, ttl=10, get=None, list=None, delete=None
        )
        mock_send_req.return_value = "успешно сохранено"
        main.main()
        mock_send_req.assert_called_once()

    @patch('main.send_request')
    @patch('builtins.print')
    @patch('argparse.ArgumentParser.parse_args')
    def test_cli_execution_get(self, mock_args, mock_print, mock_send_req):
        mock_args.return_value = MagicMock(
            user="admin", set=None, get="mykey", list=None, delete=None
        )
        mock_send_req.return_value = "myval"
        main.main()
        mock_send_req.assert_called_once()

    @patch('main.send_request')
    @patch('builtins.print')
    @patch('argparse.ArgumentParser.parse_args')
    def test_cli_execution_list(self, mock_args, mock_print, mock_send_req):
        mock_args.return_value = MagicMock(
            user="admin", set=None, get=None, list="prefix", delete=None
        )
        mock_send_req.return_value = {"prefix_key": "val"}
        main.main()
        mock_send_req.assert_called_once()

    @patch('main.send_request')
    @patch('builtins.print')
    @patch('argparse.ArgumentParser.parse_args')
    def test_cli_execution_delete(self, mock_args, mock_print, mock_send_req):
        mock_args.return_value = MagicMock(
            user="admin", set=None, get=None, list=None, delete="mykey"
        )
        mock_send_req.return_value = "успешно удалён"
        main.main()
        mock_send_req.assert_called_once()


if __name__ == '__main__':
    unittest.main()
