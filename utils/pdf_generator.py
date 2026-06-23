"""
utils/pdf_generator.py
Async PDF generation engine — keeps the CTk UI fully responsive.

Public API
----------
generate_async(fn, *args, on_done, on_error=None, **kwargs)
    Submit *fn(*args, **kwargs)* to the background worker thread.
    *on_done(result)*  is scheduled on the Tk main thread when the
    task completes successfully.
    *on_error(exc)*    is scheduled on the Tk main thread on failure.

PDFSpinner(parent)
    Lightweight indeterminate-progress overlay.  Call .start() before
    submitting and pass it as on_done/on_error wrapper so it stops
    automatically.  Exposes .start() / .stop().

Typical usage in a CTk button callback
---------------------------------------
    from utils.pdf_generator import generate_async, PDFSpinner

    def _export_pdf(self):
        data = self._current_data
        spinner = PDFSpinner(self._body)
        spinner.start()

        def _worker():
            text = rg.generate_report_card_text(data, data.get('remarks') or 'N/A')
            return rg.export_report_to_pdf(text, data)   # returns (ok, path) or bool

        def _done(result):
            spinner.stop()
            ...show success toast / open file...

        def _err(exc):
            spinner.stop()
            ...show error...

        generate_async(_worker, on_done=_done, on_error=_err)
"""
from __future__ import annotations

import concurrent.futures
import customtkinter as ctk
from typing import Callable

# Single shared executor — max_workers=2 so parallel student exports
# don't pile up unbounded threads while still staying non-blocking.
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2,
                                              thread_name_prefix="pdf_worker")


def generate_async(
    fn: Callable,
    *args,
    on_done: Callable,
    on_error: Callable | None = None,
    _poll_widget: ctk.CTkBaseClass | None = None,
    **kwargs,
) -> concurrent.futures.Future:
    """
    Run *fn(*args, **kwargs)* on a background thread.
    Schedule *on_done(result)* or *on_error(exc)* back on the Tk
    main thread once the future resolves, using .after() polling.

    Parameters
    ----------
    fn          : callable — the heavy work (PDF build, file I/O)
    on_done     : called with the return value when fn() succeeds
    on_error    : called with the exception when fn() raises
                  (default: re-raises on the main thread via after())
    _poll_widget: any live CTk widget used to call .after(); if None
                  the module tries the CTk default root.
    """
    future = _POOL.submit(fn, *args, **kwargs)

    def _poll():
        if not future.done():
            widget = _poll_widget or ctk.CTk._get_appearance_mode and _get_root()
            if widget:
                try:
                    widget.after(50, _poll)
                    return
                except Exception:
                    pass
            # No widget — spin-wait as last resort (shouldn't happen)
            import threading
            threading.Timer(0.05, _poll).start()
            return
        exc = future.exception()
        if exc:
            if on_error:
                on_error(exc)
            else:
                raise exc
        else:
            on_done(future.result())

    # Kick off the polling loop on the main thread
    widget = _poll_widget or _get_root()
    if widget:
        widget.after(50, _poll)
    else:
        import threading
        threading.Timer(0.05, _poll).start()

    return future


def _get_root():
    """Return the Tk default root window, or None."""
    try:
        import tkinter as tk
        return tk._default_root
    except Exception:
        return None


# ── Spinner overlay ───────────────────────────────────────────────────────────

class PDFSpinner:
    """
    Non-blocking indeterminate progress bar + label overlay.
    Sits inside *parent* (any CTkFrame / CTkScrollableFrame).

    Usage:
        spinner = PDFSpinner(parent)
        spinner.start()
        generate_async(..., on_done=lambda r: spinner.stop(), ...)
    """

    def __init__(self, parent: ctk.CTkBaseClass, message: str = "Generating PDF…"):
        self._parent  = parent
        self._message = message
        self._frame: ctk.CTkFrame | None = None

    def start(self):
        if self._frame:
            return  # already running
        self._frame = ctk.CTkFrame(
            self._parent,
            fg_color=(("white", "#18181B")),
            corner_radius=12,
            border_width=1,
            border_color=("#E4E4E7", "#3F3F46"),
        )
        self._frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            self._frame,
            text=f"⏳  {self._message}",
            font=("Segoe UI Variable", 13),
            text_color=("#374151", "#D1D5DB"),
        ).pack(padx=28, pady=(18, 8))

        self._bar = ctk.CTkProgressBar(
            self._frame,
            mode="indeterminate",
            width=220, height=6,
            corner_radius=3,
            progress_color=("#4F46E5", "#818CF8"),
        )
        self._bar.pack(padx=28, pady=(0, 18))
        self._bar.start()

    def stop(self):
        if not self._frame:
            return
        try:
            self._bar.stop()
            self._frame.destroy()
        except Exception:
            pass
        self._frame = None
