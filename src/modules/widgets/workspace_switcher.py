"""
workspace_switcher.py — numbered workspace indicator buttons.

The active workspace button uses the .active-workspace CSS class.
Clicking switches the WM to that workspace.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..window_manager import WindowManager


class WorkspaceSwitcherWidget(Gtk.Box):
    def __init__(self, wm: WindowManager) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=1)
        self._wm = wm
        self._buttons: list[Gtk.Button] = []
        self._last_count = 0
        self._last_current = -1

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        ws = self._wm.workspaces
        count = ws.count
        current = ws.current

        if count == self._last_count and current == self._last_current:
            return  # nothing changed

        # Rebuild buttons only when count changes
        if count != self._last_count:
            for btn in self._buttons:
                self.remove(btn)
            self._buttons.clear()

            for i in range(count):
                btn = Gtk.Button(label=str(i + 1))
                btn.set_relief(Gtk.ReliefStyle.NONE)
                btn.get_style_context().add_class("workspace")
                btn.set_tooltip_text(f"Workspace {i + 1}")
                idx = i
                btn.connect("clicked", lambda _, n=idx: self._wm.switch_workspace(n))
                self._buttons.append(btn)
                self.pack_start(btn, False, False, 0)

        # Update active class
        for i, btn in enumerate(self._buttons):
            ctx = btn.get_style_context()
            if i == current:
                ctx.add_class("active-workspace")
            else:
                ctx.remove_class("active-workspace")

        self._last_count = count
        self._last_current = current
        self.show_all()
