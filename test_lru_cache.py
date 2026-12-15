"""Tests for lru_cache.py. Run: python3 -m unittest test_lru_cache -v"""

import unittest

from lru_cache import LRUCache, memoize


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class TestLRUCache(unittest.TestCase):
    def test_evicts_least_recently_used(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertEqual(c.get("a"), 1)   # a becomes most recent
        c.put("c", 3)                      # must evict b, not a
        self.assertNotIn("b", c)
        self.assertIn("a", c)
        self.assertEqual(c.keys_oldest_first(), ["a", "c"])

    def test_update_refreshes_recency_without_growing(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("a", 10)
        self.assertEqual(len(c), 2)
        c.put("c", 3)
        self.assertEqual(c.peek("a"), 10)
        self.assertNotIn("b", c)

    def test_peek_does_not_change_order_or_stats(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertEqual(c.peek("a"), 1)
        c.put("c", 3)                      # a still oldest -> evicted
        self.assertNotIn("a", c)
        self.assertEqual((c.hits, c.misses), (0, 0))

    def test_miss_returns_default_and_counts(self):
        c = LRUCache(1)
        self.assertIsNone(c.get("nope"))
        self.assertEqual(c.get("nope", "fallback"), "fallback")
        c.put("x", 9)
        self.assertEqual(c.get("x"), 9)
        s = c.stats()
        self.assertEqual((s["hits"], s["misses"], s["hit_rate"]), (1, 2, 0.3333))

    def test_ttl_expiry_with_fake_clock(self):
        clock = FakeClock()
        c = LRUCache(3, ttl=10, clock=clock)
        c.put("a", 1)
        clock.now = 9.9
        self.assertEqual(c.get("a"), 1)
        clock.now = 10.0                   # deadline reached -> expired
        self.assertIsNone(c.get("a"))
        self.assertEqual(c.stats()["expirations"], 1)
        self.assertEqual(len(c), 0)

    def test_expired_entries_free_space_before_eviction(self):
        clock = FakeClock()
        c = LRUCache(2, ttl=5, clock=clock)
        c.put("a", 1)
        clock.now = 3
        c.put("b", 2)
        clock.now = 6                      # a expired, b still alive
        c.put("c", 3)                      # should expire a, not evict b
        self.assertIn("b", c)
        self.assertIn("c", c)
        self.assertEqual(c.stats()["evictions"], 0)

    def test_delete_and_clear(self):
        c = LRUCache(2)
        c.put("a", 1)
        self.assertTrue(c.delete("a"))
        self.assertFalse(c.delete("a"))
        c.put("b", 2)
        c.clear()
        self.assertEqual(len(c), 0)

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            LRUCache(0)
        with self.assertRaises(ValueError):
            LRUCache(1, ttl=0)

    def test_capacity_one(self):
        c = LRUCache(1)
        c.put("a", 1)
        c.put("b", 2)
        self.assertNotIn("a", c)
        self.assertEqual(c.get("b"), 2)


class TestMemoize(unittest.TestCase):
    def test_caches_and_counts_real_calls(self):
        calls = []

        @memoize(capacity=8)
        def add(a, b=0):
            calls.append((a, b))
            return a + b

        self.assertEqual(add(1, b=2), 3)
        self.assertEqual(add(1, b=2), 3)   # served from cache
        self.assertEqual(add(1), 1)        # different args -> real call
        self.assertEqual(len(calls), 2)
        add.cache_clear()
        self.assertEqual(add(1, b=2), 3)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
