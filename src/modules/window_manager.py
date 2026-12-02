"""
window_manager.py — query open windows and workspaces via EWMH/_NET atoms.

Uses python-ewmh (which wraps Xlib) to avoid shelling out to wmctrl for every
poll cycle.  Falls back gracefully when running headless or under Wayland
without XWayland (the display attribute will be None).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class WindowInfo:
    wid: int
    title: str
    pid: int
    desktop: int        # 0-indexed workspace number
    icon_name: str      # WM_ICON_NAME or WM_CLASS fallback
    wm_class: str


@dataclass
class WorkspaceInfo:
    count: int
    current: int        # 0-indexed


class WindowManager:
    """
    Thin EWMH wrapper.  Instantiate once; call refresh() each poll cycle then
    read .windows and .workspaces.
    """

    def __init__(self) -> None:
        self._ewmh = None
        self.windows: List[WindowInfo] = []
        self.workspaces = WorkspaceInfo(count=1, current=0)
        self._init_ewmh()

    # ------------------------------------------------------------------
    def _init_ewmh(self) -> None:
        try:
            from ewmh import EWMH  # type: ignore
            self._ewmh = EWMH()
        except Exception:
            # No display, missing library, or Wayland-only session
            self._ewmh = None

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        """Re-read window list and workspace state from the X server."""
        if self._ewmh is None:
            return
        try:
            self._refresh_windows()
            self._refresh_workspaces()
        except Exception:
            # X connection dropped or compositor restarted — reset state
            self.windows = []
            self.workspaces = WorkspaceInfo(count=1, current=0)
            self._init_ewmh()

    # ------------------------------------------------------------------
    def _refresh_windows(self) -> None:
        ewmh = self._ewmh
        client_list = ewmh.getClientList() or []
        active_wid = self._get_active_wid()
        result: List[WindowInfo] = []

        for w in client_list:
            try:
                wid = w.id
                title = ewmh.getWmName(w) or ""
                if isinstance(title, bytes):
                    title = title.decode("utf-8", errors="replace")
                pid = ewmh.getWmPid(w) or 0
                desktop = ewmh.getWmDesktop(w)
                if desktop is None or desktop > 0xFFFF:
                    desktop = 0
                wm_class = self._get_wm_class(w)
                icon_name = self._get_icon_name(w) or wm_class.split(".")[0]
                result.append(
                    WindowInfo(
                        wid=wid,
                        title=title[:60] + ("…" if len(title) > 60 else ""),
                        pid=pid,
                        desktop=desktop,
                        icon_name=icon_name,
                        wm_class=wm_class,
                    )
                )
            except Exception:
                continue

        self.windows = result
        self._active_wid = active_wid

    def _refresh_workspaces(self) -> None:
        ewmh = self._ewmh
        count = ewmh.getNumberOfDesktops() or 1
        current = ewmh.getCurrentDesktop() or 0
        self.workspaces = WorkspaceInfo(count=count, current=current)

    # ------------------------------------------------------------------
    def _get_active_wid(self) -> Optional[int]:
        try:
            w = self._ewmh.getActiveWindow()
            return w.id if w else None
        except Exception:
            return None

    @property
    def active_wid(self) -> Optional[int]:
        return getattr(self, "_active_wid", None)

    def _get_wm_class(self, window) -> str:
        try:
            result = window.get_wm_class()
            if result:
                return result[1] if len(result) > 1 else result[0]
        except Exception:
            pass
        return "unknown"

    def _get_icon_name(self, window) -> str:
        try:
            name = window.get_wm_icon_name()
            if isinstance(name, bytes):
                name = name.decode("utf-8", errors="replace")
            return name or ""
        except Exception:
            return ""

    # ------------------------------------------------------------------
    def focus_window(self, wid: int) -> None:
        """Ask the WM to raise and focus the given window."""
        if self._ewmh is None:
            return
        try:
            for w in (self._ewmh.getClientList() or []):
                if w.id == wid:
                    self._ewmh.setActiveWindow(w)
                    self._ewmh.display.flush()
                    return
        except Exception:
            pass

    def switch_workspace(self, index: int) -> None:
        """Ask the WM to switch to workspace *index* (0-based)."""
        if self._ewmh is None:
            return
        try:
            self._ewmh.setCurrentDesktop(index)
            self._ewmh.display.flush()
        except Exception:
            pass
