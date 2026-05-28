import time
import threading
from typing import Any, Dict, Optional
from app.json_handler import (
    load_from_file, save_atomic, insert_key,
    delete_key_from_trie, find_by_prefix
)
from app.access_control import AccessManager
import config


class KVStorage:
    """Потокобезопасное хранилище ключ-значение на основе Trie."""

    def __init__(self, file_path: str):
        """Загружает хранилище из файла и инициализирует блокировку.

        Args:
            file_path: Путь к файлу для постоянного хранения данных.
        """
        self.file_path = file_path
        self.root = load_from_file(file_path)
        self.access_manager = AccessManager()
        self.lock = threading.Lock()

    def set_val(self, key: str, value: Any, user_info: Dict[str, str],
                public: bool = True, usage_limit: Optional[int] = None,
                ttl_seconds: Optional[int] = None) -> str:
        """Сохраняет ключ и значение с метаданными прав доступа.

        Args:
            key: Ключ.
            value: Значение.
            user_info: Информация о пользователе.
            public: Доступен ли ключ другим пользователям.
            usage_limit: Максимальное количество чтений.
            ttl_seconds: Время жизни в секундах.

        Returns:
            Сообщение об успешном сохранении.
        """
        with self.lock:
            expires = (time.time() + ttl_seconds) if ttl_seconds else None
            attr = {
                'owner': user_info['name'],
                'public': public,
                'usage_limit': usage_limit,
                'usage_count': 0,
                'expires_at': expires
            }
            insert_key(self.root, key, value, attr)
            save_atomic(self.root, self.file_path)
            return "успешно сохранено"

    def get_val(self, key: str, user_info: Dict[str, str]) -> Any:
        """Возвращает значение ключа, инкрементируя счётчик использования.

        Args:
            key: Ключ.
            user_info: Данные пользователя.

        Returns:
            Значение ключа или код ошибки из config.
        """
        with self.lock:
            node = self.root
            for char in key:
                if char not in node.children:
                    return config.ERROR_KEY_NOT_FOUND
                node = node.children[char]

            if node.is_end:
                if self.access_manager.can_access(
                    user_info, node.attributes, "read"
                ):
                    count = node.attributes.get('usage_count', 0) + 1
                    node.attributes['usage_count'] = count
                    save_atomic(self.root, self.file_path)
                    return node.value
                return config.ERROR_ACCESS_DENIED
            return config.ERROR_KEY_NOT_FOUND

    def delete_key(self, key: str, user_info: Dict[str, str]) -> str:
        """Удаляет ключ, если пользователь является владельцем.

        Args:
            key: Ключ.
            user_info: Данные пользователя.

        Returns:
            Сообщение об успешном удалении или код ошибки.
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

    def list_by_prefix(self, prefix: str,
                       user_info: Dict[str, str]) -> Dict[str, Any]:
        """Возвращает все доступные ключи по префиксу.

        Args:
            prefix: Строка-префикс.
            user_info: Данные пользователя.

        Returns:
            Словарь {ключ: значение} для доступных пользователю ключей.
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
