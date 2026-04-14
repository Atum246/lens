"""
💾 Smart Cache — SQLite-backed cache with TTL support
"""

import sqlite3
import json
import time
import hashlib
import os
import threading
from typing import Optional, Any, Dict


class SmartCache:
    """
    SQLite-backed cache with automatic TTL expiration.

    Features:
    - Persistent across restarts
    - Automatic cleanup of expired entries
    - Thread-safe operations
    - Configurable TTL per entry
    - Cache size management
    """

    def __init__(self, db_path: str = "lens_cache.db", enabled: bool = True, default_ttl: int = 3600):
        self.enabled = enabled
        self.default_ttl = default_ttl
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    category TEXT DEFAULT 'general',
                    size INTEGER DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_expires_at ON cache(expires_at)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_category ON cache(category)
            """)
            conn.commit()
            conn.close()

    def _make_key(self, data: Any) -> str:
        """Generate a cache key from data"""
        if isinstance(data, str):
            raw = data
        else:
            raw = json.dumps(data, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, key_data: Any, category: str = "general") -> Optional[Any]:
        """Get a value from cache. Returns None if expired or not found."""
        if not self.enabled:
            return None

        cache_key = self._make_key(key_data)
        with self._lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT value, expires_at FROM cache WHERE key = ? AND category = ?",
                    (cache_key, category)
                )
                row = cursor.fetchone()
                conn.close()

                if row is None:
                    return None

                value_str, expires_at = row
                if time.time() > expires_at:
                    # Expired — delete it
                    self._delete_key(cache_key)
                    return None

                return json.loads(value_str)
            except Exception:
                return None

    def set(self, key_data: Any, value: Any, ttl: Optional[int] = None, category: str = "general"):
        """Set a value in cache with optional TTL"""
        if not self.enabled:
            return

        cache_key = self._make_key(key_data)
        ttl = ttl or self.default_ttl
        now = time.time()
        expires_at = now + ttl
        value_str = json.dumps(value)
        size = len(value_str.encode("utf-8"))

        with self._lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT OR REPLACE INTO cache (key, value, created_at, expires_at, category, size)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (cache_key, value_str, now, expires_at, category, size)
                )
                conn.commit()
                conn.close()
            except Exception:
                pass

    def _delete_key(self, cache_key: str):
        """Delete a specific cache key"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cache WHERE key = ?", (cache_key,))
            conn.commit()
            conn.close()
        except Exception:
            pass

    def delete(self, key_data: Any, category: str = "general"):
        """Delete a specific cache entry"""
        cache_key = self._make_key(key_data)
        self._delete_key(cache_key)

    def clear(self, category: Optional[str] = None):
        """Clear cache entries. Optionally clear only a specific category."""
        with self._lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                if category:
                    cursor.execute("DELETE FROM cache WHERE category = ?", (category,))
                else:
                    cursor.execute("DELETE FROM cache")
                conn.commit()
                conn.close()
            except Exception:
                pass

    def cleanup_expired(self):
        """Remove all expired entries"""
        with self._lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM cache WHERE expires_at < ?", (time.time(),))
                conn.commit()
                deleted = cursor.rowcount
                conn.close()
                return deleted
            except Exception:
                return 0

    def stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*), COALESCE(SUM(size), 0) FROM cache WHERE expires_at > ?", (time.time(),))
                count, total_size = cursor.fetchone()
                cursor.execute("SELECT COUNT(*) FROM cache WHERE expires_at <= ?", (time.time(),))
                expired = cursor.fetchone()[0]
                cursor.execute("SELECT category, COUNT(*) FROM cache GROUP BY category")
                categories = dict(cursor.fetchall())
                conn.close()
                return {
                    "active_entries": count,
                    "expired_entries": expired,
                    "total_size_bytes": total_size,
                    "categories": categories,
                    "db_path": self.db_path,
                }
            except Exception:
                return {"error": "Could not read cache stats"}

    def __repr__(self):
        return f"<SmartCache enabled={self.enabled} ttl={self.default_ttl}s>"
