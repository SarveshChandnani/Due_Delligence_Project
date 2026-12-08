import functools, logging, threading, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

log = logging.getLogger("dd_graph.tools")


@dataclass(frozen=True)
class ToolPolicy:
    timeout_s: float = 30.0            # max wait per attempt
    max_attempts: int = 2              # 1 = no retry
    backoff_s: float = 1.5             # wait grows: 1.5s, 3s, ...
    idempotent: bool = True            # False => NEVER retried (e.g. sends email)
    permanent_errors: frozenset = frozenset({
        "AuthenticationError", "InvalidAPIKeyError", "BadRequestError",
        "ForbiddenError", "UsageLimitExceededError", "ValidationError"})
    max_concurrent: int = 4            # bulkhead: cap parallel calls to this tool
    breaker_threshold: int = 5         # consecutive failures before "open"
    breaker_cooldown_s: float = 60.0   # fail fast for this long once open
    max_output_chars: int = 6000       # protect the model's context
    unavailable_msg: str = (
        "TOOL_UNAVAILABLE: {tool} failed. Do not call it again. "
        "Continue without it and state what could not be verified.")


class ToolUnavailable(Exception):
    """Raised when a tool gave up. The message is written for the model."""


class _Runtime:
    """Per-tool live state: concurrency cap and circuit breaker."""
    def __init__(self, policy: ToolPolicy):
        self.sem = threading.BoundedSemaphore(policy.max_concurrent)
        self.lock = threading.Lock()
        self.failures = 0
        self.open_until = 0.0

    def is_open(self) -> bool:
        return time.monotonic() < self.open_until

    def success(self):
        with self.lock:
            self.failures = 0

    def failure(self, policy: ToolPolicy):
        with self.lock:
            self.failures += 1
            if self.failures >= policy.breaker_threshold:
                self.open_until = time.monotonic() + policy.breaker_cooldown_s
                self.failures = 0
                log.error("circuit opened for %.0fs", policy.breaker_cooldown_s)


_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="tool")
_runtimes: dict[str, _Runtime] = {}
_runtimes_lock = threading.Lock()


def _runtime(name: str, policy: ToolPolicy) -> _Runtime:
    with _runtimes_lock:
        return _runtimes.setdefault(name, _Runtime(policy))


def _truncate(value, limit: int):
    return value[:limit] if isinstance(value, str) and len(value) > limit else value


def run_with_policy(name: str, policy: ToolPolicy, call):
    """Run call() under the policy. Returns its result or raises ToolUnavailable."""
    msg = policy.unavailable_msg.format(tool=name)
    rt = _runtime(name, policy)

    if rt.is_open():                                   # fail fast, don't wait again
        log.warning("tool=%s skipped (circuit open)", name)
        raise ToolUnavailable(msg)

    attempts = policy.max_attempts if policy.idempotent else 1
    t0 = time.perf_counter()
    last_kind = "unknown"

    with rt.sem:        
        for attempt in range(1, attempts + 1):
            try:
                result = _pool.submit(call).result(timeout=policy.timeout_s)
                rt.success()
                log.info("tool=%s ok attempt=%d seconds=%.1f",
                         name, attempt, time.perf_counter() - t0)
                return _truncate(result, policy.max_output_chars)
            except Exception as e:
                last_kind = "Timeout" if isinstance(e, TimeoutError) else type(e).__name__
                if last_kind in policy.permanent_errors:
                    break                              
                if attempt < attempts:
                    time.sleep(policy.backoff_s * attempt)

    rt.failure(policy)
    log.warning("tool=%s gave up kind=%s seconds=%.1f", name, last_kind, time.perf_counter() - t0)
    raise ToolUnavailable(msg)