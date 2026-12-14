import hashlib
import time
from collections import OrderedDict

MAX_ENTRIES = 128
TTL_SECONDS = 3600  # 1 hour


class LRUCache:
    def __init__(self, max_entries: int = MAX_ENTRIES, ttl: int = TTL_SECONDS):
        self._store: OrderedDict[str, tuple[float, object]] = OrderedDict()
        self._max = max_entries
        self._ttl = ttl

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    def get(self, text: str):
        key = self._hash(text)
        if key not in self._store:
            return None
        ts, value = self._store[key]
        if time.monotonic() - ts > self._ttl:
            del self._store[key]
            return None
        self._store.move_to_end(key)
        return value

    def put(self, text: str, value: object) -> None:
        key = self._hash(text)
        self._store[key] = (time.monotonic(), value)
        self._store.move_to_end(key)
        while len(self._store) > self._max:
            self._store.popitem(last=False)
