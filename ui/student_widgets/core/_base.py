"""
_base.py — Shared constants and helpers for all student_widgets submodules.
"""
import customtkinter as ctk

BG     = ("#FAFAFA", "#0A0A0A")
CARD   = ("#FFFFFF", "#161616")
BORDER = ("#E4E4E7", "#2D2D2D")


def _resolve(color):
    """Return the correct hex string for the current CTk appearance mode."""
    if isinstance(color, tuple):
        return color[0] if ctk.get_appearance_mode() == "Light" else color[1]
    return color
