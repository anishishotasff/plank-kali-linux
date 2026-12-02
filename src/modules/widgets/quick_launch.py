"""
quick_launch.py — pinned tool buttons read from config["pinned"].

Each button shows the tool's icon (from the GTK icon theme or a fallback),
launches the configured command on click, and shows the tool name on hover.
"""

from __future__ import annotations

import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..config import Config


class QuickLaunchBar(Gtk.Box):
    """A horizontal strip of icon-only buttons for pinned tools."""

    def __init__(self, config: Config) -> None:
        super().__init__(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=2,
            name="quick-launch",
        )
        self._config = config
        self._build()

    def _build(self) -> None:
        for item in self._config.pinned:
            btn = self._make_button(item)
            self.pack_start(btn, False, False, 0)

    def _make_button(self, item: dict) -> Gtk.Button:
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.set_tooltip_text(item.get("name", item.get("command", "")))

        icon_name = item.get("icon", "application-x-executable")
        img = Gtk.Image()
        # Try to load from theme; fall back to generic icon
        theme = Gtk.IconTheme.get_default()
        if theme.has_icon(icon_name):
            img.set_from_icon_name(icon_name, Gtk.IconSize.SMALL_TOOLBAR)
        else:
            img.set_from_icon_name("application-x-executable", Gtk.IconSize.SMALL_TOOLBAR)
        btn.add(img)

        cmd = item.get("command", "")
        btn.connect("clicked", lambda _, c=cmd: _launch(cmd=c))
        return btn


def _launch(cmd: str) -> None:
    try:
        subprocess.Popen(
            cmd,
            shell=True,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as exc:
        print(f"[quick-launch] error: {exc}")
