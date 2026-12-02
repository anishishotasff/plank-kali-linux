"""
window_list.py — scrollable row of open-window buttons.

Each button shows the window's WM_CLASS icon and a truncated title.
The active window's button is styled with the .active-window CSS class.
Clicking a button focuses that window.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..window_manager import WindowManager
from ..config import Config


_MAX_TITLE_LEN = 30


class WindowListWidget(Gtk.ScrolledWindow):
    def __init__(self, wm: WindowManager, config: Config) -> None:
        super().__init__()
        self._wm = wm
        self._config = config

        self.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        self.set_propagate_natural_width(True)

        self._box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self.add(self._box)

        self._buttons: dict = {}   # wid -> Gtk.Button

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        windows = self._wm.windows
        active_wid = self._wm.active_wid
        current_wids = {w.wid for w in windows}

        # Remove stale buttons
        for wid in list(self._buttons.keys()):
            if wid not in current_wids:
                self._box.remove(self._buttons.pop(wid))

        # Add or update
        for win in windows:
            if win.wid not in self._buttons:
                btn = self._make_button(win)
                self._buttons[win.wid] = btn
                self._box.pack_start(btn, False, False, 0)
                btn.show_all()
            else:
                btn = self._buttons[win.wid]

            # Update title
            lbl = btn.get_child()
            if isinstance(lbl, Gtk.Box):
                for child in lbl.get_children():
                    if isinstance(child, Gtk.Label):
                        title = win.title[:_MAX_TITLE_LEN]
                        if len(win.title) > _MAX_TITLE_LEN:
                            title += "…"
                        child.set_text(title)

            # Highlight active window
            ctx = btn.get_style_context()
            if win.wid == active_wid:
                ctx.add_class("active-window")
            else:
                ctx.remove_class("active-window")

        self._box.show_all()

    # ------------------------------------------------------------------
    def _make_button(self, win) -> Gtk.Button:
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.set_tooltip_text(win.title)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        # Icon from icon theme using wm_class
        img = Gtk.Image()
        icon_name = win.icon_name.lower().replace(" ", "-")
        theme = Gtk.IconTheme.get_default()
        if theme.has_icon(icon_name):
            img.set_from_icon_name(icon_name, Gtk.IconSize.MENU)
        elif theme.has_icon(win.wm_class.lower()):
            img.set_from_icon_name(win.wm_class.lower(), Gtk.IconSize.MENU)
        else:
            img.set_from_icon_name("application-x-executable", Gtk.IconSize.MENU)
        box.pack_start(img, False, False, 0)

        title = win.title[:_MAX_TITLE_LEN]
        if len(win.title) > _MAX_TITLE_LEN:
            title += "…"
        lbl = Gtk.Label(label=title, xalign=0)
        box.pack_start(lbl, False, False, 0)

        btn.add(box)
        wid = win.wid
        btn.connect("clicked", lambda _, w=wid: self._wm.focus_window(w))
        return btn
