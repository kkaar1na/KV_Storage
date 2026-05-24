import time
import threading
from app.json_handler import load_from_file, save_atomic, insert_key, delete_key_from_trie
from app.access_control import AccessManager
import config

class KVStorage:
    def __init__(self, file_path):
        self.file_path = file_path
        self.root = load_from_file(file_path)
        self.access_manager = AccessManager()
        self.lock = threading.Lock()

    def set_val(self, key, value, user_info, public=True, usage_limit=None, ttl_seconds=None):
        with self.lock:
            attr = {
                'owner': user_info['name'],
                'public': public,
                'usage_limit': usage_limit,
                'usage_count': 0,
                'expires_at': (time.time() + ttl_seconds) if ttl_seconds else None
            }
            insert_key(self.root, key, value, attr)
            save_atomic(self.root, self.file_path)
            return "успешно сохранено"

    def get_val(self, key, user_info):
        with self.lock:
            node = self.root
            for char in key:
                if char not in node.children:
                    return config.ERROR_KEY_NOT_FOUND
                node = node.children[char]

            if node.is_end:
                if self.access_manager.can_access(user_info, node.attributes, "read"):
                    node.attributes['usage_count'] = node.attributes.get('usage_count', 0) + 1
                    save_atomic(self.root, self.file_path)
                    return node.value
                return config.ERROR_ACCESS_DENIED
            return config.ERROR_KEY_NOT_FOUND

    def delete_key(self, key, user_info):
        with self.lock:
            node = self.root
            for char in key:
                if char not in node.children:
                    return config.ERROR_KEY_NOT_FOUND
                node = node.children[char]

            if not node.is_end:
                return config.ERROR_KEY_NOT_FOUND

            if not self.access_manager.is_owner(user_info, node.attributes):
                return config.ERROR_OWNER_ONLY

            delete_key_from_trie(self.root, key)
            save_atomic(self.root, self.file_path)
            return f"ключ '{key}' успешно удалён"