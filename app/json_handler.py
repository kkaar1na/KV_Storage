import json
import os
import zlib
from app.trie_node import TrieNode


def load_from_file(file_path: str) -> TrieNode:
    """
    Загружает сжатые данные префиксного дерева из файла и декомпрессирует их.
    """
    if not os.path.exists(file_path):
        return TrieNode()
    try:
        with open(file_path, 'rb') as f:
            compressed_data = f.read()
            if not compressed_data:
                return TrieNode()
            decompressed_data = zlib.decompress(compressed_data)
            data = json.loads(decompressed_data.decode('utf-8'))
            return TrieNode.from_dict(data)
    except (json.JSONDecodeError, FileNotFoundError, zlib.error):
        return TrieNode()


def save_atomic(root: TrieNode, file_path: str) -> None:
    """
    Атомарно сохраняет структуру дерева в файл с предварительным сжатием zlib.
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    temp_path = file_path + ".tmp"

    data = root.to_dict()
    json_str = json.dumps(data, separators=(',', ':'))
    compressed_data = zlib.compress(json_str.encode('utf-8'))

    with open(temp_path, 'wb') as f:
        f.write(compressed_data)

    os.replace(temp_path, file_path)


def insert_key(root: TrieNode, key: str, value: any, attributes: dict) -> None:
    """
    Вставляет или обновляет ключ в префиксном дереве, задавая значение и атрибуты.
    """
    node = root
    for char in key:
        if char not in node.children:
            node.children[char] = TrieNode()
        node = node.children[char]
    node.is_end = True
    node.value = value
    node.attributes = attributes


def delete_key_from_trie(root: TrieNode, key: str) -> bool:
    """
    Сбрасывает флаг терминальности узла, удаляя логическую связь ключа.
    """
    node = root
    for char in key:
        if char not in node.children:
            return False
        node = node.children[char]

    if not node.is_end:
        return False

    node.is_end = False
    node.value = None
    node.attributes = {}

    return True


def find_by_prefix(root: TrieNode, prefix: str) -> dict:
    """
    Находит узел префикса и собирает все вложенные терминальные ключи с их данными.
    """
    node = root
    for char in prefix:
        if char not in node.children:
            return {}
        node = node.children[char]

    results = {}

    def _dfs(current_node: TrieNode, current_path: str) -> None:
        if current_node.is_end:
            results[current_path] = {
                "value": current_node.value,
                "attributes": current_node.attributes
            }
        for char, next_node in current_node.children.items():
            _dfs(next_node, current_path + char)

    _dfs(node, prefix)
    return results