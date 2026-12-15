"""A small LRU cache, written from scratch for practice.

LRU = Least Recently Used. Think of a small shelf that holds only a few
books: every time you pick a book up, it goes back on the front of the
shelf. When the shelf is full and a new book arrives, the book at the
back -- the one nobody has touched for the longest time -- is removed.

That is exactly what browsers, databases and Python's own
functools.lru_cache do to keep memory bounded while keeping the
"hot" data close at hand.

Features:
- fixed capacity, least-recently-used entry evicted first
- optional per-cache TTL (entries expire after N seconds)
- hit / miss / eviction statistics
- peek() that reads without changing the eviction order
- a @memoize decorator built on top of the cache

Only the standard library is used. No code was copied from anywhere;
the behaviour was re-implemented from the LRU idea itself.
"""

from __future__ import annotations

import functools
import time
from collections import OrderedDict
from typing import Any, Callable, Hashable, Optional

_MISSING = object()


class LRUCache:
    """Bounded cache that evicts the least recently used entry.

    >>> cache = LRUCache(capacity=2)
    >>> cache.put("a", 1); cache.put("b", 2)
    >>> cache.get("a")          # "a" is now most recently used
    1
    >>> cache.put("c", 3)       # full -> evicts "b", not "a"
    >>> "b" in cache, "a" in cache
    (False, True)
    """

    def __init__(self, capacity: int, ttl: Optional[float] = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive when given")
        self.capacity = capacity
        self.ttl = ttl
        self._clock = clock
        # OrderedDict keeps insertion order; we maintain the invariant
        # "front = least recently used, back = most recently used"
        # by move_to_end() on every access. Values are (value, deadline)
        # where deadline is None when the entry never expires.
        self._data: "OrderedDict[Hashable, tuple[Any, Optional[float]]]" = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.expirations = 0

    # -- internal helpers -------------------------------------------------
    def _deadline(self) -> Optional[float]:
        return None if self.ttl is None else self._clock() + self.ttl

    def _expired(self, deadline: Optional[float]) -> bool:
        return deadline is not None and self._clock() >= deadline

    def _purge_expired(self) -> None:
        if self.ttl is None:
            return
        stale = [k for k, (_, d) in self._data.items() if self._expired(d)]
        for key in stale:
            del self._data[key]
            self.expirations += 1

    # -- core API ----------------------------------------------------------
    def get(self, key: Hashable, default: Any = None) -> Any:
        """Return the value for key, marking it most recently used."""
        entry = self._data.get(key, _MISSING)
        if entry is _MISSING:
            self.misses += 1
            return default
        value, deadline = entry
        if self._expired(deadline):
            del self._data[key]
            self.expirations += 1
            self.misses += 1
            return default
        self._data.move_to_end(key)
        self.hits += 1
        return value

    def peek(self, key: Hashable, default: Any = None) -> Any:
        """Like get(), but does NOT change the eviction order or stats."""
        entry = self._data.get(key, _MISSING)
        if entry is _MISSING:
            return default
        value, deadline = entry
        return default if self._expired(deadline) else value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, marking it most recently used."""
        self._purge_expired()
        if key in self._data:
            self._data[key] = (value, self._deadline())
            self._data.move_to_end(key)
            return
        while len(self._data) >= self.capacity:
            self._data.popitem(last=False)  # evict least recently used
            self.evictions += 1
        self._data[key] = (value, self._deadline())

    def delete(self, key: Hashable) -> bool:
        """Remove key if present. Returns True when something was removed."""
        return self._data.pop(key, _MISSING) is not _MISSING

    def clear(self) -> None:
        self._data.clear()

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {
            "size": len(self),
            "capacity": self.capacity,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hits / total, 4) if total else 0.0,
            "evictions": self.evictions,
            "expirations": self.expirations,
        }

    # -- container protocol -------------------------------------------------
    def __contains__(self, key: Hashable) -> bool:
        entry = self._data.get(key, _MISSING)
        return entry is not _MISSING and not self._expired(entry[1])

    def __len__(self) -> int:
        self._purge_expired()
        return len(self._data)

    def keys_oldest_first(self) -> list:
        """Keys from least to most recently used (the eviction order)."""
        self._purge_expired()
        return list(self._data.keys())

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"LRUCache(size={len(self)}/{self.capacity}, ttl={self.ttl})"


def memoize(capacity: int = 128, ttl: Optional[float] = None):
    """Decorator: cache a function's results in an LRUCache.

    Arguments must be hashable (numbers, strings, tuples...).
    The wrapped function gains .cache (the LRUCache) and .cache_clear().
    """
    def decorator(func: Callable) -> Callable:
        cache = LRUCache(capacity=capacity, ttl=ttl)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            result = cache.get(key, _MISSING)
            if result is _MISSING:
                result = func(*args, **kwargs)
                cache.put(key, result)
            return result

        wrapper.cache = cache
        wrapper.cache_clear = cache.clear
        return wrapper

    return decorator


if __name__ == "__main__":
    calls = 0

    @memoize(capacity=3)
    def slow_square(n: int) -> int:
        global calls
        calls += 1
        return n * n

    for n in [2, 3, 2, 4, 5, 2]:
        print(f"square({n}) = {slow_square(n)}")
    print("real computations:", calls)   # 2,3,4,5 -> but 3 was evicted? no: see stats
    print("cache stats:", slow_square.cache.stats())
