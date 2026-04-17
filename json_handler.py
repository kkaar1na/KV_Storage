import json
import os
import zlib
import base64


def create_default_file(path):
    folder = os.path.dirname(path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder)

    if not os.path.exists(path):
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({}, file)


def pack_value(value):
    text = json.dumps(value, ensure_ascii=False)
    data = text.encode('utf-8')
    compressed = zlib.compress(data)
    return base64.b64encode(compressed).decode('utf-8')


def unpack_value(value):
    compressed = base64.b64decode(value.encode('utf-8'))
    data = zlib.decompress(compressed)
    text = data.decode('utf-8')
    return json.loads(text)


def load_from_file(path):
    create_default_file(path)

    with open(path, 'r', encoding='utf-8') as file:
        raw = json.load(file)

    result = {}
    for key in raw:
        result[key] = unpack_value(raw[key])
    return result


def save_atomic(data, path):
    create_default_file(path)

    temp_path = path + '.tmp'
    prepared = {}

    for key in data:
        prepared[key] = pack_value(data[key])

    with open(temp_path, 'w', encoding='utf-8') as file:
        json.dump(prepared, file, ensure_ascii=False, indent=4)

    os.replace(temp_path, path)