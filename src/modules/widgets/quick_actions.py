"""
quick_actions.py — lock / suspend / logout / reboot / shutdown menu.

Reboot and shutdown show a confirmation dialog before executing.
Nothing here requires root; systemctl reboot/poweroff work for the
logged-in user via logind.
"""

from __future__ import annotations

import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..config import Config


class QuickActionsButton(Gtk.MenuButton):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._qa = config.quick_actions

        icon = Gtk.Image.new_from_icon_name("system-shutdown", Gtk.IconSize.MENU)
        self.add(icon)
        self.set_tooltip_text("Quick Actions")
        self.set_relief(Gtk.ReliefStyle.NONE)

        self.set_popup(self._build_menu())

    # ------------------------------------------------------------------
    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        actions = [
            ("🔒  Lock Screen",  self._qa.get("lock_command",    "xflock4"),    False),
            ("💤  Suspend",      self._qa.get("suspend_command", "systemctl suspend"), False),
            ("🚪  Log Out",      self._qa.get("logout_command",  "xfce4-session-logout --logout"), False),
            None,  # separator
            ("🔄  Reboot",       self._qa.get("reboot_command",  "systemctl reboot"),  True),
            ("⏻   Shut Down",    self._qa.get("shutdown_command","systemctl poweroff"), True),
        ]

        for entry in actions:
            if entry is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            label, cmd, needs_confirm = entry
            item = Gtk.MenuItem(label=label)
            item.connect(
                "activate",
                lambda _, c=cmd, nc=needs_confirm, lbl=label: self._run(c, nc, lbl),
            )
            menu.append(item)

        menu.show_all()
        return menu

    # ------------------------------------------------------------------
    def _run(self, cmd: str, needs_confirm: bool, label: str) -> None:
        if needs_confirm:
            dlg = Gtk.MessageDialog(
                transient_for=self.get_toplevel(),
                modal=True,
                message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.YES_NO,
                text=f"Are you sure you want to {label.strip()}?",
            )
            response = dlg.run()
            dlg.destroy()
            if response != Gtk.ResponseType.YES:
                return

        try:
            subprocess.Popen(
                cmd,
                shell=True,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            print(f"[quick-actions] error running '{cmd}': {exc}")
