"""
clipboard_indicator.py — clipboard history indicator (optional extra).

Monitors the GTK clipboard for changes, keeps a capped history list,
and shows a menu of recent entries.  Clicking an entry restores it to
the clipboard.

This module is imported by taskbar_window only when config.clipboard.enabled
is True.
"""

from __future__ import annotations

from collections import deque
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from ..config import Config

_PREVIEW_LEN = 40


class ClipboardIndicator(Gtk.MenuButton):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._max_entries = config.clipboard.get("max_entries", 20)
        self._history: deque[str] = deque(maxlen=self._max_entries)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self._icon = Gtk.Image.new_from_icon_name("edit-paste", Gtk.IconSize.MENU)
        self._counter = Gtk.Label(label="0")
        box.pack_start(self._icon, False, False, 0)
        box.pack_start(self._counter, False, False, 0)
        self.add(box)

        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_tooltip_text("Clipboard history")

        self._clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self._clipboard.connect("owner-change", self._on_clipboard_change)

        self.connect("button-press-event", self._on_press)

    # ------------------------------------------------------------------
    def _on_clipboard_change(self, clipboard, event) -> None:
        text = clipboard.wait_for_text()
        if text and (not self._history or self._history[-1] != text):
            self._history.append(text)
            self._counter.set_text(str(len(self._history)))

    def _on_press(self, widget, event) -> bool:
        menu = self._build_menu()
        menu.popup_at_widget(widget, 0, 0, None)
        menu.show_all()
        return False

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()
        if not self._history:
            item = Gtk.MenuItem(label="(empty)")
            item.set_sensitive(False)
            menu.append(item)
        else:
            for text in reversed(self._history):
                preview = text.replace("\n", " ")[:_PREVIEW_LEN]
                if len(text) > _PREVIEW_LEN:
                    preview += "…"
                item = Gtk.MenuItem(label=preview)
                item.set_tooltip_text(text[:200])
                item.connect("activate", lambda _, t=text: self._restore(t))
                menu.append(item)
            menu.append(Gtk.SeparatorMenuItem())
            clear = Gtk.MenuItem(label="Clear history")
            clear.connect("activate", lambda _: self._clear())
            menu.append(clear)
        return menu

    def _restore(self, text: str) -> None:
        self._clipboard.set_text(text, -1)
        self._clipboard.store()

    def _clear(self) -> None:
        self._history.clear()
        self._counter.set_text("0")
