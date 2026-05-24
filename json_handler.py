import json, os, zlib, base64
from trie_node import TrieNode

def pack_value(data_dict):
    text = json.dumps(data_dict, ensure_ascii=False)
    return base64.b64encode(zlib.compress(text.encode('utf-8'))).decode('utf-8')

def unpack_value(value):
    if not isinstance(value, str): return value
    data = zlib.decompress(base64.b64decode(value.encode('utf-8')))
    return json.loads(data.decode('utf-8'))

def _insert(root, key, value, attributes):
    node = root
    for char in key:
        node = node.children.setdefault(char, TrieNode())
    node.is_end = True
    node.value = value
    node.attributes = attributes

def load_from_file(path):
    if not os.path.exists(path): return TrieNode()
    with open(path, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    root = TrieNode()
    for key, encoded_val in raw.items():
        data = unpack_value(encoded_val)
        _insert(root, key, data['value'], data['attributes'])
    return root

def save_atomic(root_node, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    flat_data = root_node.to_dict()
    prepared = {}
    for k, v in flat_data.items():
        prepared[k] = pack_value(v)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(prepared, f, ensure_ascii=False, indent=4)
    os.replace(path + '.tmp', path)