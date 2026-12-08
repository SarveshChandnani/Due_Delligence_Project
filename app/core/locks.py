import asyncio
import weakref


class KeyedLocks:
    """One asyncio.Lock per key; entries disappear once nobody holds or awaits them."""

    def __init__(self):
        self._locks: "weakref.WeakValueDictionary[str, asyncio.Lock]" = weakref.WeakValueDictionary()

    def get(self, key: str) -> asyncio.Lock:
        lock = self._locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[key] = lock
        return lock


chat_locks = KeyedLocks()        # per process; fine while you run one worker