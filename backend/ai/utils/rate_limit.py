import time
from collections import deque

from config.settings import AI_TPM_LIMIT


def estimate_tokens(*texts) -> int:
    """Rough token estimate (4 chars ~= 1 token)."""
    total_chars = sum(len(t) for t in texts if t)
    return max(1, total_chars // 4)


class TokenRateLimiter:
    """Sliding-window TPM limiter shared across all AI calls.

    Keeps track of how many tokens we consumed in the last 60 seconds and
    sleeps before each call until the estimated usage fits inside the budget.
    """

    def __init__(self, limit_per_minute: int = AI_TPM_LIMIT):
        self.limit = limit_per_minute
        self._usage: deque = deque()

    def _prune(self, now: float):
        cutoff = now - 60.0
        while self._usage and self._usage[0][0] < cutoff:
            self._usage.popleft()

    @property
    def used_in_window(self) -> int:
        now = time.monotonic()
        self._prune(now)
        return sum(tokens for _, tokens in self._usage)

    def wait_for(self, tokens: int):
        while True:
            used = self.used_in_window

            # A single request whose estimate exceeds the per-minute budget must
            # still be allowed through once the window is idle; otherwise it would
            # wait forever (used can never drop below 0).
            if used == 0 or used + tokens <= self.limit:
                return

            window_left = 60.0
            if self._usage:
                oldest, _ = self._usage[0]
                window_left = max(0.0, (oldest + 60.0) - time.monotonic())

            time.sleep(min(1.0, max(0.1, window_left)))

    def record(self, tokens: int):
        self._usage.append((time.monotonic(), tokens))


rate_limiter = TokenRateLimiter()


def retry_with_backoff(fn, *args, retry_after_getter=None, **kwargs):
    """Call fn with exponential backoff on 413/429 rate-limit errors.

    retry_after_getter: optional callable taking the error and returning
    seconds to wait (from a Retry-After header), or None.
    """
    from config.settings import AI_RETRY_ATTEMPTS, AI_RETRY_BASE_DELAY

    delay = AI_RETRY_BASE_DELAY

    for attempt in range(AI_RETRY_ATTEMPTS):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            status_code = getattr(e, "status_code", None) or getattr(e, "status", None)

            if status_code not in (413, 429) or attempt == AI_RETRY_ATTEMPTS - 1:
                raise

            wait = None

            if retry_after_getter:
                wait = retry_after_getter(e)

            if not wait:
                wait = delay * (2 ** attempt)

            time.sleep(min(wait, 60.0))

    raise RuntimeError("unreachable")