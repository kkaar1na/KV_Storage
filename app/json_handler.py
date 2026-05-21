import json
import os
import zlib
from app.trie_node import TrieNode


def load_from_file(file_path):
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


def save_atomic(root, file_path):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    temp_path = file_path + ".tmp"

    data = root.to_dict()
    json_str = json.dumps(data, separators=(',', ':'))
    compressed_data = zlib.compress(json_str.encode('utf-8'))

    with open(temp_path, 'wb') as f:
        f.write(compressed_data)

    os.replace(temp_path, file_path)


def insert_key(root, key, value, attributes):
    node = root
    for char in key:
        if char not in node.children:
            node.children[char] = TrieNode()
        node = node.children[char]
    node.is_end = True
    node.value = value
    node.attributes = attributes


def delete_key_from_trie(root, key):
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