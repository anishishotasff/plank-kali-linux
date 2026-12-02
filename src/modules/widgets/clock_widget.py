"""
clock_widget.py — 24-hour clock with configurable timezone.

Tooltip shows the full local date and the current UTC time, which is useful
for correlating timestamps in penetration test reports.
"""

from __future__ import annotations

import datetime
import zoneinfo

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from ..config import Config


class ClockWidget(Gtk.Label):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._fmt = config.clock.get("format", "%H:%M:%S")
        self._tz_name = config.clock.get("timezone", "")
        self._tz = self._resolve_tz(self._tz_name)

        self.get_style_context().add_class("clock")
        self._update()
        # Update every second
        GLib.timeout_add_seconds(1, self._update)

    # ------------------------------------------------------------------
    def _update(self) -> bool:
        now_local = datetime.datetime.now(tz=self._tz)
        self.set_text(now_local.strftime(self._fmt))

        if self._config.clock.get("show_date_tooltip", True):
            now_utc = datetime.datetime.now(tz=datetime.timezone.utc)
            tooltip = (
                f"{now_local.strftime('%A, %d %B %Y')}\n"
                f"Local: {now_local.strftime('%H:%M:%S %Z')}\n"
                f"UTC:   {now_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}"
            )
            self.set_tooltip_text(tooltip)
        return True  # keep timer alive

    @staticmethod
    def _resolve_tz(name: str):
        if not name:
            return datetime.datetime.now().astimezone().tzinfo
        try:
            return zoneinfo.ZoneInfo(name)
        except Exception:
            print(f"[clock] unknown timezone '{name}', falling back to local")
            return datetime.datetime.now().astimezone().tzinfo
