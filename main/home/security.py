import hashlib

from django.core.cache import cache


def rate_limit_exceeded(scope: str, identity: str, limit: int, period: int) -> bool:
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    key = f"auth:{scope}:{digest}"

    if cache.add(key, 1, timeout=period):
        count = 1
    else:
        try:
            count = cache.incr(key)
        except ValueError:
            if cache.add(key, 1, timeout=period):
                count = 1
            else:
                count = cache.incr(key)

    return count > limit
