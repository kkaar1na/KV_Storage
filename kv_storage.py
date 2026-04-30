from json_handler import load_from_file, save_atomic, _insert
from access_control import AccessManager


class KVStorage:
    def __init__(self, file_path):
        self.file_path = file_path
        self.root = load_from_file(file_path)
        self.access_manager = AccessManager()

    def set_val(self, key, value, user_info, public=True):
        attr = {'owner': user_info['name'], 'public': public}
        _insert(self.root, key, value, attr)
        save_atomic(self.root, self.file_path)
        return "успешно сохранено"

    def get_val(self, key, user_info):
        node = self.root
        for char in key:
            if char not in node.children:
                return "ключ не найден"
            node = node.children[char]

        if node.is_end:
            if self.access_manager.can_access(user_info, node.attributes, "read"):
                return node.value
            return "ошибка: доступ запрещен"
        return "ключ не найден"

    def list_keys(self, user_info, prefix=None):
        if prefix is not None:
            keys = self.root.collect_keys_with_prefix(prefix, user_info, self.access_manager, "read")
        else:
            keys = self.root.get_all_keys(user_info, self.access_manager, "read")

        if not keys:
            return "нет доступных ключей"

        return keys

    def delete_key(self, key, user_info):
        node = self.root
        for char in key:
            if char not in node.children:
                return "ключ не найден"
            node = node.children[char]

        if not node.is_end:
            return "ключ не найден"

        if not self.access_manager.can_access(user_info, node.attributes, "delete"):
            return "ошибка: доступ запрещен (только владелец)"

        node.is_end = False
        node.value = None
        node.attributes = {}

        save_atomic(self.root, self.file_path)
        return f"ключ '{key}' успешно удалён"