import time
from typing import Dict, Any


class AccessManager:
    """Менеджер контроля доступа к ресурсам.

    Отвечает за проверку прав пользователя на основе политик.
    """

    def __init__(self):
        """Инициализирует менеджер доступа с набором политик."""
        self.policies = [
            {"action": "any", "condition": self.is_owner},
            {"action": "read", "condition": self.is_public}
        ]

    def is_owner(self, subject: Dict[str, Any],
                 resource_attr: Dict[str, Any]) -> bool:
        """Проверяет, является ли пользователь владельцем ресурса.

        Args:
            subject: Данные пользователя, должен содержать ключ 'name'.
            resource_attr: Атрибуты ресурса, должен содержать ключ 'owner'.

        Returns:
            True, если имя пользователя совпадает с владельцем ресурса.
        """
        return subject.get('name') == resource_attr.get('owner')

    def is_public(self, subject: Dict[str, Any],
                  resource_attr: Dict[str, Any]) -> bool:
        """Проверяет, является ли ресурс публичным.

        Args:
            subject: Данные пользователя.
            resource_attr: Атрибуты ресурса, должен содержать ключ 'public'.

        Returns:
            True, если ресурс публичный, иначе False.
        """
        return resource_attr.get('public') is True

    def check_limits(self, resource_attr: Dict[str, Any]) -> bool:
        """Проверяет лимиты TTL и количества использований ключа.

        Args:
            resource_attr: Атрибуты ресурса.

        Returns:
            False, если срок TTL истёк или лимит чтений исчерпан.
        """
        expires_at = resource_attr.get('expires_at')
        if expires_at and time.time() > expires_at:
            return False

        usage_limit = resource_attr.get('usage_limit')
        usage_count = resource_attr.get('usage_count', 0)
        if usage_limit is not None and usage_count >= usage_limit:
            return False

        return True

    def can_access(self, subject: Dict[str, Any],
                   resource_attr: Dict[str, Any],
                   action: str) -> bool:
        """Проверяет общую возможность доступа субъекта к ресурсу.

        Args:
            subject: Данные пользователя (содержит 'name').
            resource_attr: Атрибуты ресурса (owner, public, лимиты).
            action: Запрашиваемое действие.

        Returns:
            True, если доступ разрешён, иначе False.
        """
        if not self.check_limits(resource_attr):
            return False

        for policy in self.policies:
            if policy['action'] == "any" or policy['action'] == action:
                if policy['condition'](subject, resource_attr):
                    return True
        return False
