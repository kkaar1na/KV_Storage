from json_handler import load_from_file, save_atomic


class KVStorage:
    def __init__(self, file_path):
        self.file_path = file_path
        self.data = load_from_file(file_path)

    def save(self):
        save_atomic(self.data, self.file_path)

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def get(self, key):
        if key in self.data:
            return self.data[key]
        return None

    def delete(self, key):
        if key in self.data:
            del self.data[key]
            self.save()
            return True
        return False

    def clear(self):
        self.data = {}
        self.save()

    def list_keys(self, show_values=False):
        result = []
        for key in self.data:
            if show_values:
                result.append(str(key) + ' = ' + str(self.data[key]))
            else:
                result.append(key)
        return result

    def info(self):
        return len(self.data)