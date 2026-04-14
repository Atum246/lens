"""
📊 Rate Limiter — Auto-throttling and request management
"""

import time
import threading
import random
from typing import Optional, Dict, List
from collections import defaultdict
from dataclasses import dataclass, field


# 🎭 User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 OPR/111.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/115.0",
]


@dataclass
class EngineState:
    """Track state for a specific engine/domain"""
    last_request_time: float = 0.0
    request_count: int = 0
    cooldown_until: float = 0.0
    consecutive_failures: int = 0


class RateLimiter:
    """
    Rate limiter with per-engine throttling and user agent rotation.

    Features:
    - Per-engine request tracking
    - Automatic cooldown on failures
    - Configurable delays between requests
    - User agent rotation
    - Thread-safe operations
    """

    def __init__(
        self,
        enabled: bool = True,
        min_delay: float = 0.5,
        max_delay: float = 2.0,
        cooldown_after_failures: int = 3,
        cooldown_duration: float = 60.0,
        requests_per_minute: int = 30,
        rotate_user_agents: bool = True,
    ):
        self.enabled = enabled
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.cooldown_after_failures = cooldown_after_failures
        self.cooldown_duration = cooldown_duration
        self.requests_per_minute = requests_per_minute
        self.rotate_user_agents = rotate_user_agents

        self._engines: Dict[str, EngineState] = defaultdict(EngineState)
        self._lock = threading.Lock()
        self._request_times: List[float] = []

    def wait(self, engine: str = "default"):
        """Wait appropriate time before making a request to an engine"""
        if not self.enabled:
            return

        with self._lock:
            state = self._engines[engine]
            now = time.time()

            # Check cooldown
            if now < state.cooldown_until:
                wait_time = state.cooldown_until - now
                time.sleep(wait_time)

            # Check per-minute limit
            self._request_times = [t for t in self._request_times if now - t < 60]
            if len(self._request_times) >= self.requests_per_minute:
                oldest = self._request_times[0]
                wait_time = 60 - (now - oldest) + 0.5
                if wait_time > 0:
                    time.sleep(wait_time)

            # Apply inter-request delay
            if state.last_request_time > 0:
                elapsed = now - state.last_request_time
                delay = random.uniform(self.min_delay, self.max_delay)
                if elapsed < delay:
                    time.sleep(delay - elapsed)

            state.last_request_time = time.time()
            state.request_count += 1
            self._request_times.append(time.time())

    def report_success(self, engine: str = "default"):
        """Report a successful request"""
        if not self.enabled:
            return
        with self._lock:
            self._engines[engine].consecutive_failures = 0

    def report_failure(self, engine: str = "default"):
        """Report a failed request — may trigger cooldown"""
        if not self.enabled:
            return
        with self._lock:
            state = self._engines[engine]
            state.consecutive_failures += 1

            if state.consecutive_failures >= self.cooldown_after_failures:
                # Enter cooldown — exponential backoff
                backoff = self.cooldown_duration * (2 ** (state.consecutive_failures - self.cooldown_after_failures))
                state.cooldown_until = time.time() + min(backoff, 600)  # Max 10 minutes

    def get_user_agent(self) -> str:
        """Get a user agent string, optionally rotated"""
        if self.rotate_user_agents:
            return random.choice(USER_AGENTS)
        return USER_AGENTS[0]

    def get_engine_stats(self, engine: str = "default") -> Dict:
        """Get stats for a specific engine"""
        with self._lock:
            state = self._engines.get(engine, EngineState())
            now = time.time()
            return {
                "engine": engine,
                "total_requests": state.request_count,
                "last_request": state.last_request_time,
                "consecutive_failures": state.consecutive_failures,
                "in_cooldown": now < state.cooldown_until,
                "cooldown_remaining": max(0, state.cooldown_until - now),
            }

    def reset_engine(self, engine: str):
        """Reset state for a specific engine"""
        with self._lock:
            if engine in self._engines:
                del self._engines[engine]

    def __repr__(self):
        return f"<RateLimiter enabled={self.enabled} rpm={self.requests_per_minute}>"
