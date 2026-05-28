from typing import Dict, Any, Optional


class TrieNode:
    """Узел префиксного дерева (Trie).

    Каждый узел может содержать:
    - ссылки на дочерние узлы (children),
    - флаг окончания ключа (is_end),
    - значение, связанное с ключом (value),
    - атрибуты доступа и лимитов (attributes).
    """

    def __init__(self):
        """Инициализирует пустой узел дерева."""
        self.children: Dict[str, 'TrieNode'] = {}
        self.is_end: bool = False
        self.value: Optional[Any] = None
        self.attributes: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        """Преобразует узел и потомков в словарь для сериализации.

        Returns:
            Словарь с полями: children, is_end, value, attributes.
        """
        return {
            "children": {
                char: child.to_dict() for char, child in self.children.items()
            },
            "is_end": self.is_end,
            "value": self.value,
            "attributes": self.attributes
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'TrieNode':
        """Восстанавливает узел и потомков из словаря.

        Args:
            data: Словарь с полями children, is_end, value, attributes.

        Returns:
            Восстановленный узел TrieNode.
        """
        node = TrieNode()
        node.is_end = data.get("is_end", False)
        node.value = data.get("value")
        node.attributes = data.get("attributes", {})
        for char, child_data in data.get("children", {}).items():
            node.children[char] = TrieNode.from_dict(child_data)
        return node
