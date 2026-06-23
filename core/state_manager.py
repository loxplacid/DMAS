"""
state_manager.py
================
Centralised reactive state — UI listens to State, never touches DB directly.
Pattern: Observer / pub-sub.  Inspired by React's unidirectional data flow.

Improvements over v1
--------------------
1. Namespaced keys  — "student.3.assignments" instead of "assignments_3"
   • invalidate_ns("student.3") wipes every key under that prefix in one call
   • useful at logout: invalidate_ns("student.{id}") clears all cached data

2. TTL caching      — each key can carry a time-to-live (seconds)
   • get() returns None for expired entries (triggers re-fetch on next dispatch)
   • dispatch() skips the in-flight guard if the cached value has expired

3. Derived state    — derive(key, deps, fn)
   • fn(*dep_values) is called whenever any dep changes
   • result is stored under key and pushed to its own subscribers
   • pure / side-effect-free; fn receives current values of all deps

4. Narrowed locking — two separate locks
   • _dispatch_lock  : RLock — guards _inflight only (re-entrant so listeners
                       can safely call set() without deadlock)
   • _data_lock      : RLock — guards _data + _expires reads/writes

Backward compatibility
----------------------
• state.get / set / subscribe / unsubscribe / dispatch / invalidate / fetch_async
  all keep the same signatures — existing code works unchanged.
• Flat keys ("assignments_3") still work; namespaced form is preferred for new code.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

# Sentinel — distinguishes "key not present" from "key present with value None"
_MISSING = object()


class _State:
    """
    Singleton application state store.

    Key naming convention (preferred):
        "student.{id}.assignments"
        "student.{id}.radar"
        "student.{id}.attendance_heatmap"
        "student.{id}.attendance_counts"
        "student.{id}.doubts"
        "student.{id}.avg_submission_speed"
        "db_status"

    Legacy flat keys ("assignments_{id}") are still accepted.
    """

    _instance = None
    _init_lock = threading.Lock()

    def __new__(cls):
        with cls._init_lock:
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._data:      dict[str, Any]            = {}
                inst._expires:   dict[str, float]          = {}   # key → epoch expiry
                inst._listeners: dict[str, list[Callable]] = {}
                inst._derived:   dict[str, tuple]          = {}   # key → (deps, fn)
                inst._inflight:  set[str]                  = set()
                inst._data_lock     = threading.RLock()
                inst._dispatch_lock = threading.RLock()
                cls._instance = inst
        return cls._instance

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _is_expired(self, key: str) -> bool:
        exp = self._expires.get(key)
        return exp is not None and time.monotonic() > exp

    def _notify(self, key: str, value: Any, tk_root=None):
        """Push value to all listeners for key, then recompute any derived keys."""
        listeners = list(self._listeners.get(key, []))
        for cb in listeners:
            if tk_root:
                tk_root.after(0, lambda c=cb, v=value: c(v))
            else:
                try:
                    cb(value)
                except Exception:
                    pass

        # Recompute derived keys that depend on this key
        for dkey, (deps, fn) in list(self._derived.items()):
            if key in deps:
                self._recompute_derived(dkey, deps, fn, tk_root)

    def _recompute_derived(self, dkey: str, deps: tuple, fn: Callable,
                           tk_root=None):
        dep_values = [self._data.get(d) for d in deps]
        try:
            result = fn(*dep_values)
        except Exception:
            return
        with self._data_lock:
            self._data[dkey] = result
        self._notify(dkey, result, tk_root)

    # ── Read ──────────────────────────────────────────────────────────────────

    def get(self, key: str, default=None):
        """
        Return cached value for key, or default if missing / expired.
        Expired entries are treated as absent (but not deleted — dispatch
        will overwrite them on next fetch).
        """
        with self._data_lock:
            if self._is_expired(key):
                return default
            return self._data.get(key, default)

    # ── Write ─────────────────────────────────────────────────────────────────

    def set(self, key: str, value: Any, _tk_root=None, ttl: float | None = None):
        """
        Store value and notify listeners.

        ttl  — seconds until this entry is considered stale (None = never expires).
               On next get() after expiry the value is treated as absent.
               On next dispatch() after expiry the in-flight guard is bypassed.
        """
        with self._data_lock:
            self._data[key] = value
            if ttl is not None:
                self._expires[key] = time.monotonic() + ttl
            else:
                self._expires.pop(key, None)

        with self._dispatch_lock:
            self._inflight.discard(key)

        self._notify(key, value, _tk_root)

    # ── Invalidate ────────────────────────────────────────────────────────────

    def invalidate(self, key: str):
        """Remove cached value so the next dispatch() re-fetches from DB."""
        with self._data_lock:
            self._data.pop(key, None)
            self._expires.pop(key, None)
        with self._dispatch_lock:
            self._inflight.discard(key)

    def invalidate_ns(self, prefix: str):
        """
        Invalidate all keys that start with prefix.

        Example:
            state.invalidate_ns("student.3")
            # clears student.3.assignments, student.3.radar, etc.
        """
        with self._data_lock:
            keys = [k for k in self._data if k == prefix or k.startswith(prefix + ".")]
            for k in keys:
                self._data.pop(k, None)
                self._expires.pop(k, None)
        with self._dispatch_lock:
            for k in keys:
                self._inflight.discard(k)

    # ── Subscribe / unsubscribe ───────────────────────────────────────────────

    def subscribe(self, key: str, callback: Callable):
        self._listeners.setdefault(key, [])
        if callback not in self._listeners[key]:
            self._listeners[key].append(callback)

    def unsubscribe(self, key: str, callback: Callable):
        lst = self._listeners.get(key, [])
        if callback in lst:
            lst.remove(callback)

    # ── Derived / computed state ──────────────────────────────────────────────

    def derive(self, key: str, deps: list[str], fn: Callable):
        """
        Register a derived key whose value is fn(*dep_values).

        fn is called whenever any dep changes.  The result is stored under key
        and pushed to key's subscribers.

        Example — combine attendance counts into a percentage:
            state.derive(
                "student.3.attendance_pct",
                ["student.3.attendance_counts"],
                lambda counts: (counts[0] / counts[1] * 100) if counts and counts[1] else 0
            )
        """
        self._derived[key] = (tuple(deps), fn)
        # Compute immediately if all deps are already cached
        if all(self.get(d) is not None for d in deps):
            self._recompute_derived(key, tuple(deps), fn)

    # ── Dispatch: deduplicated async fetch → state update ─────────────────────

    def dispatch(self, key: str, fetch_fn: Callable, tk_root=None,
                 force: bool = False, ttl: float | None = None):
        """
        Run fetch_fn in a background thread and push the result into state[key].

        Deduplication
        -------------
        If a fetch for key is already in-flight the call is a no-op, preventing
        duplicate DB queries on rapid re-renders.

        TTL bypass
        ----------
        If the cached value for key has expired it is treated as absent, so the
        in-flight guard is bypassed even without force=True.

        Parameters
        ----------
        key      : state key to store the result under
        fetch_fn : zero-argument callable that returns the data
        tk_root  : Tk root window — if given, listeners are called via after(0,…)
        force    : always re-fetch, ignoring in-flight guard and cached value
        ttl      : seconds to cache the result before treating it as stale
        """
        with self._dispatch_lock:
            expired = self._is_expired(key)
            if not force and not expired and key in self._inflight:
                return
            self._inflight.add(key)

        def _run():
            try:
                result = fetch_fn()
            except Exception:
                result = None
            self.set(key, result, _tk_root=tk_root, ttl=ttl)

        threading.Thread(target=_run, daemon=True).start()

    # ── Legacy alias ──────────────────────────────────────────────────────────

    def fetch_async(self, key: str, fetch_fn: Callable, tk_root=None):
        """Alias for dispatch(force=True) — kept for backward compatibility."""
        self.dispatch(key, fetch_fn, tk_root=tk_root, force=True)


# Public singleton
state = _State()
