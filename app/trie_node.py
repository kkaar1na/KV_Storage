import zlib
import base64
import json

class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_end = False
        self.value = None
        self.attributes = {}

    def to_dict(self) -> dict:
        """
        Преобразует узел префиксного дерева и его потомков в словарь.
        """
        return {
            "children": {char: child.to_dict() for char, child in self.children.items()},
            "is_end": self.is_end,
            "value": self.value,
            "attributes": self.attributes
        }

    @staticmethod
    def from_dict(data: dict) -> 'TrieNode':
        """
        Восстанавливает узел префиксного дерева и его потомков из словаря.
        """
        node = TrieNode()
        node.is_end = data.get("is_end", False)
        node.value = data.get("value")
        node.attributes = data.get("attributes", {})
        for char, child_data in data.get("children", {}).items():
            node.children[char] = TrieNode.from_dict(child_data)
        return node