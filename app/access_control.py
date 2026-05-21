import time

class AccessManager:
    def __init__(self):
        self.policies = [
            {"action": "any", "condition": self.is_owner},
            {"action": "read", "condition": self.is_public}
        ]

    def is_owner(self, subject, resource_attr):
        return subject.get('name') == resource_attr.get('owner')

    def is_public(self, subject, resource_attr):
        return resource_attr.get('public') is True

    def check_limits(self, resource_attr):
        expires_at = resource_attr.get('expires_at')
        if expires_at and time.time() > expires_at:
            return False

        usage_limit = resource_attr.get('usage_limit')
        usage_count = resource_attr.get('usage_count', 0)
        if usage_limit is not None and usage_count >= usage_limit:
            return False

        return True

    def can_access(self, subject, resource_attr, action):
        if not self.check_limits(resource_attr):
            return False

        for policy in self.policies:
            if policy['action'] == "any" or policy['action'] == action:
                if policy['condition'](subject, resource_attr):
                    return True
        return False