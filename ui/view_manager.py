import customtkinter as ctk

class ViewManager:
    def __init__(self, container: ctk.CTkFrame):
        self._container = container
        self._views: dict[str, ctk.CTkFrame | None] = {}
        self._factories: dict[str, callable] = {}
        self._current: ctk.CTkFrame | None = None
        self._current_key: str | None = None
        self._building: set[str] = set()

    def register_lazy(self, key: str, factory):
        self._factories[key] = factory

    def show_view(self, key: str):
        if key not in self._views:
            factory = self._factories.get(key)
            if factory:
                self._views[key] = factory()
            else:
                raise ValueError(f"View '{key}' is not registered")

        if self._current:
            self._current.pack_forget()

        self._current = self._views[key]
        self._current.pack(side="top", fill="both", expand=True)
