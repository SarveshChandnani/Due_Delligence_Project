import functools
from app.tools.policies import get_policy
from app.tools.resilience import run_with_policy, ToolUnavailable


def with_policy(name: str):
    """Apply the named tool's ResiliencePolicy (timeout, retries, limits, breaker)."""
    def deco(fn):
        @functools.wraps(fn)            # keeps __name__, __doc__, and the signature
        def wrapper(*args, **kwargs):
            try:
                return run_with_policy(name, get_policy(name), lambda: fn(*args, **kwargs))
            except ToolUnavailable as u:
                return str(u)           # a readable message for the model, never an exception
        return wrapper
    return deco