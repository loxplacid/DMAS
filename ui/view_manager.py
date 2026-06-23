"""
view_manager.py — Frame switcher with 100ms loading bar + memory management.
"""
from __future__ import annotations
import gc
import threading
import customtkinter as ctk
from ui.loading_bar import LoadingBar

try:
    import matplotlib.pyplot as plt
    _MPL_AVAILABLE = True
except ImportError:
    _MPL_AVAILABLE = False


class ViewManager:
    def __init__(self, container: ctk.CTkFrame):
        self._container    = container
        self._views:       dict[str, ctk.CTkFrame | None] = {}
        self._factories:   dict[str, callable]            = {}
        self._current:     ctk.CTkFrame | None            = None
        self._current_key: str | None                     = None
        self._building:    set[str]                       = set()
        self._lb           = LoadingBar(container)

    # ── Registration ──────────────────────────────────────────────────────────

    # Whether a key's view should be destroyed when hidden (lazy views always
    # are; static views registered via register() are kept alive).
    _LAZY_KEYS: set[str]

    def register(self, key: str, view: ctk.CTkFrame):
        """Register a pre-built, persistent view (never auto-destroyed)."""
        self._views[key] = view
        if not hasattr(self, "_LAZY_KEYS"):
            self._LAZY_KEYS = set()

    def register_lazy(self, key: str, factory):
        """Register a factory; the view is built on first show and destroyed on hide."""
        if not hasattr(self, "_LAZY_KEYS"):
            self._LAZY_KEYS = set()
        self._views[key]     = None
        self._factories[key] = factory
        self._LAZY_KEYS.add(key)

    # ── Navigation ────────────────────────────────────────────────────────────

    def show(self, key: str):
        if key not in self._views:
            raise KeyError(f"ViewManager: unknown key '{key}'")

        # Already visible
        if self._current_key == key and self._views[key] is not None:
            return

        # Pre-built persistent view — instant swap
        lazy_keys = getattr(self, "_LAZY_KEYS", set())
        if self._views[key] is not None and key not in lazy_keys:
            self._swap(key)
            return

        # Lazy view: build (or rebuild after destruction)
        if key in self._building:
            return
        self._building.add(key)
        self._lb.start()
        self._container.after(0, lambda: self._build_and_swap(key))

    def _build_and_swap(self, key: str):
        try:
            factory = self._factories.get(key)
            if factory:
                self._views[key] = factory()
        except Exception as exc:
            print(f"ViewManager: error building '{key}': {exc}")
        finally:
            self._lb.stop()
            self._building.discard(key)
        if self._views[key] is not None:
            self._swap(key)

    # ── Memory management ─────────────────────────────────────────────────────

    def _destroy_view(self, key: str):
        """Destroy a lazy view's widget tree, close Matplotlib figures, run GC."""
        view = self._views.get(key)
        if view is None:
            return
        # 1. Give the view a chance to release its own resources
        on_hide = getattr(view, "on_hide", None)
        if callable(on_hide):
            try:
                on_hide()
            except Exception:
                pass
        # 2. Close all open Matplotlib figures to free canvas memory
        if _MPL_AVAILABLE:
            try:
                plt.close("all")
            except Exception:
                pass
        # 3. Destroy every child widget explicitly before the frame itself
        try:
            for child in view.winfo_children():
                try:
                    child.destroy()
                except Exception:
                    pass
            view.destroy()
        except Exception:
            pass
        # 4. Clear the cache so the factory rebuilds fresh on next visit
        self._views[key] = None
        # 5. Prompt CPython to collect the now-unreferenced widget objects
        gc.collect()

    # ── Navigation ────────────────────────────────────────────────────────────

    def _swap(self, key: str):
        target = self._views[key]
        if self._current is target:
            return
        prev_key = self._current_key
        if self._current is not None:
            try:
                self._current.pack_forget()
            except Exception:
                pass
            # Destroy lazy views immediately on hide to free RAM
            lazy_keys = getattr(self, "_LAZY_KEYS", set())
            if prev_key and prev_key in lazy_keys:
                self._destroy_view(prev_key)
                # target ref still valid — it was not the one destroyed
        target.pack(fill="both", expand=True)
        self._current     = target
        self._current_key = key
        on_show = getattr(target, "on_show", None)
        if callable(on_show):
            on_show()

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def current_key(self) -> str | None:
        return self._current_key
