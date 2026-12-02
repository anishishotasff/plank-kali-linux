"""
system_tray.py — network, VPN, battery, and volume indicators.

Each indicator is a compact label or icon+label combo updated from
SystemMonitor's SystemState.  The network label shows interface names
and reveals IPs on hover via a tooltip.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from ..system_monitor import SystemMonitor, SystemState
from ..config import Config


class SystemTrayWidget(Gtk.Box):
    def __init__(self, monitor: SystemMonitor, config: Config) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._monitor = monitor
        self._config = config

        self._net_label = Gtk.Label(label="⬡ net")
        self._net_label.set_tooltip_text("No data yet")
        self.pack_start(self._net_label, False, False, 0)

        self._vpn_label = Gtk.Label(label="")
        self._vpn_label.get_style_context().add_class("vpn-ok")
        self.pack_start(self._vpn_label, False, False, 0)

        self._bat_label = Gtk.Label(label="")
        self.pack_start(self._bat_label, False, False, 0)

        self._vol_label = Gtk.Label(label="")
        self.pack_start(self._vol_label, False, False, 0)

    # ------------------------------------------------------------------
    def update(self, state: SystemState) -> None:
        self._update_network(state)
        self._update_vpn(state)
        self._update_battery(state)
        self._update_volume(state)

    # ------------------------------------------------------------------
    def _update_network(self, state: SystemState) -> None:
        ifaces = state.interfaces
        if not ifaces:
            self._net_label.set_text("⬡ no net")
            self._net_label.set_tooltip_text("")
            return

        wanted = self._config.network.get("interfaces", [])
        up_names = [
            name for name, info in ifaces.items()
            if info.up and name in wanted
        ]
        if not up_names:
            # Show first up interface if none of the wanted ones are up
            up_names = [name for name, info in ifaces.items() if info.up]

        display = " ".join(up_names) if up_names else "⬡"
        self._net_label.set_text(f"⬡ {display}")

        # Build tooltip with IPs
        lines = []
        for name, info in sorted(ifaces.items()):
            status = "up" if info.up else "down"
            addrs = ", ".join(info.addresses) if info.addresses else "no IP"
            lines.append(f"{name}: {status}  {addrs}")
        self._net_label.set_tooltip_text("\n".join(lines) if lines else "No interfaces")

    def _update_vpn(self, state: SystemState) -> None:
        ctx = self._vpn_label.get_style_context()
        if not self._config.network.get("expect_vpn", False):
            self._vpn_label.set_text("")
            return

        if state.vpn_up:
            self._vpn_label.set_text("🔒 VPN")
            ctx.remove_class("vpn-warning")
            ctx.add_class("vpn-ok")
            self._vpn_label.set_tooltip_text("VPN interface is up")
        else:
            self._vpn_label.set_text("⚠ NO VPN")
            ctx.remove_class("vpn-ok")
            ctx.add_class("vpn-warning")
            self._vpn_label.set_tooltip_text(
                "No VPN interface (tun0/wg0) is up — traffic may be unprotected"
            )

    def _update_battery(self, state: SystemState) -> None:
        pct = state.battery_percent
        if pct is None:
            self._bat_label.set_text("")
            return

        icon = _battery_icon(pct, state.battery_charging)
        charging = "⚡" if state.battery_charging else ""
        self._bat_label.set_text(f"{icon}{charging} {pct}%")
        self._bat_label.set_tooltip_text(
            f"Battery: {pct}% {'(charging)' if state.battery_charging else '(discharging)'}"
        )

    def _update_volume(self, state: SystemState) -> None:
        vol = state.volume_percent
        if vol is None:
            self._vol_label.set_text("")
            return

        if state.volume_muted:
            icon = "🔇"
        elif vol == 0:
            icon = "🔈"
        elif vol < 50:
            icon = "🔉"
        else:
            icon = "🔊"

        mute_str = " (muted)" if state.volume_muted else ""
        self._vol_label.set_text(f"{icon} {vol}%")
        self._vol_label.set_tooltip_text(f"Volume: {vol}%{mute_str}")


def _battery_icon(pct: int, charging: bool | None) -> str:
    if charging:
        return "🔋"
    if pct > 75:
        return "🔋"
    if pct > 40:
        return "🔋"
    if pct > 15:
        return "🪫"
    return "⚠"
