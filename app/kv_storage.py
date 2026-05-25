import time
import threading
from app.json_handler import load_from_file, save_atomic, insert_key, delete_key_from_trie, find_by_prefix
from app.access_control import AccessManager
import config


class KVStorage:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.root = load_from_file(file_path)
        self.access_manager = AccessManager()
        self.lock = threading.Lock()

    def set_val(self, key: str, value: any, user_info: dict, public: bool = True, usage_limit: int = None,
                ttl_seconds: int = None) -> str:
        """
        Сохраняет ключ и значение в хранилище с метаданными прав доступа и лимитов.
        """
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

    def get_val(self, key: str, user_info: dict) -> any:
        """
        Возвращает значение ключа, инкрементируя лимит, если доступ разрешен.
        """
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

    def delete_key(self, key: str, user_info: dict) -> str:
        """
        Удаляет ключ из дерева, если текущий пользователь является владельцем.
        """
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

    def list_by_prefix(self, prefix: str, user_info: dict) -> dict:
        """
        Возвращает все доступные ключи и значения по префиксу с обновлением счетчиков чтения.
        """
        with self.lock:
            raw_results = find_by_prefix(self.root, prefix)
            accessible_results = {}
            needs_save = False

            for key, data in raw_results.items():
                attr = data["attributes"]
                if self.access_manager.can_access(user_info, attr, "read"):
                    accessible_results[key] = data["value"]
                    attr['usage_count'] = attr.get('usage_count', 0) + 1
                    needs_save = True

            if needs_save:
                save_atomic(self.root, self.file_path)

            return accessible_results