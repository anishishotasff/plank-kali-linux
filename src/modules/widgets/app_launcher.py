"""
app_launcher.py — application launcher menu button.

Builds a hierarchical Gtk.Menu the first time the button is clicked, then
caches it.  Re-scans .desktop files on each open so new installs appear
without restarting the bar.
"""

from __future__ import annotations

import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from ..desktop_parser import load_applications, CATEGORY_MAP, OTHER_GROUP
from ..config import Config


class AppLauncherButton(Gtk.MenuButton):
    """A menu button labelled '⌖ Apps' that shows grouped application entries."""

    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._menu: Gtk.Menu | None = None

        label = Gtk.Label(label="⌖ Apps")
        self.add(label)
        self.set_tooltip_text("Application Launcher")
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.connect("button-press-event", self._on_press)

    # ------------------------------------------------------------------
    def _on_press(self, widget, event) -> bool:
        menu = self._build_menu()
        menu.popup_at_widget(
            widget,
            Gdk_anchor_hints_workaround(),
            Gdk_anchor_hints_workaround(),
            None,
        )
        menu.show_all()
        return False

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()
        groups = load_applications()

        # Pentest groups first, then Other
        ordered_groups = list(CATEGORY_MAP.keys()) + [OTHER_GROUP]

        for group_name in ordered_groups:
            entries = groups.get(group_name, [])
            if not entries:
                continue

            # Group header as a disabled menu item acting as a label
            header = Gtk.MenuItem(label=f"── {group_name} ──")
            header.set_sensitive(False)
            menu.append(header)

            for entry in entries:
                item = self._make_item(entry)
                menu.append(item)

            menu.append(Gtk.SeparatorMenuItem())

        return menu

    def _make_item(self, entry) -> Gtk.MenuItem:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        # Try to load theme icon
        icon_img = Gtk.Image()
        try:
            icon_img.set_from_icon_name(entry.icon, Gtk.IconSize.MENU)
        except Exception:
            icon_img.set_from_icon_name("application-x-executable", Gtk.IconSize.MENU)
        box.pack_start(icon_img, False, False, 0)

        lbl = Gtk.Label(label=entry.name, xalign=0)
        box.pack_start(lbl, True, True, 0)

        item = Gtk.MenuItem()
        item.add(box)
        if entry.comment:
            item.set_tooltip_text(entry.comment)

        cmd = entry.exec_cmd
        terminal = entry.terminal
        item.connect("activate", lambda _, c=cmd, t=terminal: _launch(c, t))
        return item


def _launch(cmd: str, needs_terminal: bool) -> None:
    if needs_terminal:
        cmd = f"xfce4-terminal -e {cmd}"
    try:
        subprocess.Popen(
            cmd,
            shell=True,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as exc:
        print(f"[app-launcher] launch error: {exc}")


def Gdk_anchor_hints_workaround():
    """Return a simple Gdk.Gravity that keeps the popup below the button."""
    from gi.repository import Gdk
    return Gdk.Gravity.SOUTH_WEST
