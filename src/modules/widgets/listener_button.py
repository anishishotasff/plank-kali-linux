"""
listener_button.py — "Start Listener" quick-launch button.

Prompts for a port number, then opens a terminal running:
    nc -lvnp <port>

The terminal command is configurable (default: xfce4-terminal -e).
"""

from __future__ import annotations

import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..config import Config


class ListenerButton(Gtk.Button):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        icon = Gtk.Image.new_from_icon_name("network-receive", Gtk.IconSize.MENU)
        box.pack_start(icon, False, False, 0)
        box.pack_start(Gtk.Label(label="Listen"), False, False, 0)
        self.add(box)

        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_tooltip_text("Start a netcat listener (nc -lvnp <port>)")
        self.connect("clicked", self._on_click)

    # ------------------------------------------------------------------
    def _on_click(self, _) -> None:
        default_port = self._config.listener.get("default_port", 4444)
        port = self._prompt_port(default_port)
        if port is None:
            return

        term_cmd = self._config.listener.get("terminal_command", "xfce4-terminal -e")
        nc_cmd = f"nc -lvnp {port}"
        full_cmd = f'{term_cmd} "{nc_cmd}"'

        try:
            subprocess.Popen(
                full_cmd,
                shell=True,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            self._show_error(f"Failed to start listener: {exc}")

    # ------------------------------------------------------------------
    def _prompt_port(self, default: int) -> int | None:
        """Show a simple dialog asking for a port number."""
        dlg = Gtk.Dialog(
            title="Start Listener",
            transient_for=self.get_toplevel(),
            modal=True,
        )
        dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("Start", Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)

        content = dlg.get_content_area()
        content.set_spacing(8)
        content.set_margin_start(12)
        content.set_margin_end(12)
        content.set_margin_top(12)
        content.set_margin_bottom(12)

        content.add(Gtk.Label(label="Port to listen on:", xalign=0))

        spin = Gtk.SpinButton.new_with_range(1, 65535, 1)
        spin.set_value(default)
        spin.set_activates_default(True)
        content.add(spin)

        dlg.show_all()
        response = dlg.run()
        port = int(spin.get_value())
        dlg.destroy()

        if response == Gtk.ResponseType.OK:
            return port
        return None

    def _show_error(self, msg: str) -> None:
        dlg = Gtk.MessageDialog(
            transient_for=self.get_toplevel(),
            modal=True,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK,
            text=msg,
        )
        dlg.run()
        dlg.destroy()
