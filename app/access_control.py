import time

class AccessManager:
    def __init__(self):
        self.policies = [
            {"action": "any", "condition": self.is_owner},
            {"action": "read", "condition": self.is_public}
        ]

    def is_owner(self, subject: dict, resource_attr: dict) -> bool:
        """
        Проверяет, является ли пользователь владельцем ресурса.
        """
        return subject.get('name') == resource_attr.get('owner')

    def is_public(self, subject: dict, resource_attr: dict) -> bool:
        """
        Проверяет, является ли ресурс публичным.
        """
        return resource_attr.get('public') is True

    def check_limits(self, resource_attr: dict) -> bool:
        """
        Проверяет лимиты времени жизни (TTL) и количества использований ключа.
        """
        expires_at = resource_attr.get('expires_at')
        if expires_at and time.time() > expires_at:
            return False

        usage_limit = resource_attr.get('usage_limit')
        usage_count = resource_attr.get('usage_count', 0)
        if usage_limit is not None and usage_count >= usage_limit:
            return False

        return True

    def can_access(self, subject: dict, resource_attr: dict, action: str) -> bool:
        """
        Проверяет общую возможность доступа субъекта к ресурсу по действию и лимитам.
        """
        if not self.check_limits(resource_attr):
            return False

        for policy in self.policies:
            if policy['action'] == "any" or policy['action'] == action:
                if policy['condition'](subject, resource_attr):
                    return True
        return False