"""In-memory login attempt throttling and API rate limiting."""
from collections import defaultdict, deque
from threading import Lock
import time
from typing import Deque, Dict, Tuple


class LoginThrottler:
    """Tracks failed login attempts per identifier (IP or email) within a sliding window."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 300) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> None:
        q = self._attempts[key]
        while q and now - q[0] > self.window_seconds:
            q.popleft()

    def is_blocked(self, key: str) -> Tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            q = self._attempts[key]
            if len(q) >= self.max_attempts:
                retry_after = max(1, int(self.window_seconds - (now - q[0])))
                return True, retry_after
            return False, 0

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            self._attempts[key].append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


login_throttler = LoginThrottler()
