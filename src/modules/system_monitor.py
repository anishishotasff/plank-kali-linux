"""
system_monitor.py — poll network interfaces, VPN state, battery, and volume.

All reads are done synchronously in a background thread via GLib.idle_add to
hand results back to the GTK main thread without blocking the UI.
"""

from __future__ import annotations

import os
import re
import socket
import struct
import subprocess
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class InterfaceInfo:
    name: str
    up: bool
    addresses: List[str] = field(default_factory=list)   # IPv4 addresses


@dataclass
class SystemState:
    interfaces: Dict[str, InterfaceInfo] = field(default_factory=dict)
    vpn_up: bool = False
    battery_percent: Optional[int] = None
    battery_charging: Optional[bool] = None
    volume_percent: Optional[int] = None
    volume_muted: bool = False


# ---------------------------------------------------------------------------
# Network helpers
# ---------------------------------------------------------------------------
def _get_interfaces() -> Dict[str, InterfaceInfo]:
    """Read /proc/net/dev for interface names, then get IP via /sys and ip."""
    interfaces: Dict[str, InterfaceInfo] = {}

    # Parse /proc/net/dev for all interface names
    try:
        with open("/proc/net/dev") as fh:
            for line in fh:
                line = line.strip()
                if ":" not in line:
                    continue
                name = line.split(":")[0].strip()
                if name == "lo":
                    continue
                up = _interface_is_up(name)
                addrs = _get_ipv4(name)
                interfaces[name] = InterfaceInfo(name=name, up=up, addresses=addrs)
    except OSError:
        pass

    return interfaces


def _interface_is_up(name: str) -> bool:
    """Check operstate via /sys/class/net/<if>/operstate."""
    path = f"/sys/class/net/{name}/operstate"
    try:
        with open(path) as fh:
            state = fh.read().strip()
        return state in ("up", "unknown")
    except OSError:
        return False


def _get_ipv4(name: str) -> List[str]:
    """Return IPv4 addresses for an interface using the `ip` command."""
    addrs: List[str] = []
    try:
        out = subprocess.check_output(
            ["ip", "-4", "addr", "show", name],
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).decode()
        for m in re.finditer(r"inet\s+(\d+\.\d+\.\d+\.\d+)", out):
            addrs.append(m.group(1))
    except Exception:
        pass
    return addrs


# ---------------------------------------------------------------------------
# Battery helpers (reads /sys/class/power_supply)
# ---------------------------------------------------------------------------
def _get_battery() -> Tuple[Optional[int], Optional[bool]]:
    """Return (percent, is_charging) or (None, None) if no battery."""
    supply_base = "/sys/class/power_supply"
    if not os.path.isdir(supply_base):
        return None, None

    for name in os.listdir(supply_base):
        path = os.path.join(supply_base, name)
        type_file = os.path.join(path, "type")
        try:
            with open(type_file) as fh:
                if fh.read().strip() != "Battery":
                    continue
        except OSError:
            continue

        cap: Optional[int] = None
        charging: Optional[bool] = None

        try:
            with open(os.path.join(path, "capacity")) as fh:
                cap = int(fh.read().strip())
        except (OSError, ValueError):
            pass

        try:
            with open(os.path.join(path, "status")) as fh:
                status = fh.read().strip()
            charging = status in ("Charging", "Full")
        except OSError:
            pass

        if cap is not None:
            return cap, charging

    return None, None


# ---------------------------------------------------------------------------
# Volume helpers (PulseAudio via pactl / ALSA fallback)
# ---------------------------------------------------------------------------
def _get_volume() -> Tuple[Optional[int], bool]:
    """Return (volume_percent, is_muted).  Tries pactl first, then amixer."""
    # --- pactl ---
    try:
        out = subprocess.check_output(
            ["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).decode()
        m = re.search(r"(\d+)%", out)
        if m:
            vol = int(m.group(1))
            muted_out = subprocess.check_output(
                ["pactl", "get-sink-mute", "@DEFAULT_SINK@"],
                stderr=subprocess.DEVNULL,
                timeout=2,
            ).decode()
            muted = "yes" in muted_out.lower()
            return vol, muted
    except Exception:
        pass

    # --- amixer fallback ---
    try:
        out = subprocess.check_output(
            ["amixer", "get", "Master"],
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).decode()
        m = re.search(r"\[(\d+)%\]", out)
        muted = "[off]" in out
        if m:
            return int(m.group(1)), muted
    except Exception:
        pass

    return None, False


# ---------------------------------------------------------------------------
# Main monitor class
# ---------------------------------------------------------------------------
class SystemMonitor:
    """
    Collects system state off the main thread.  Call start() once; the
    on_update callback is invoked on the GLib main loop with a SystemState.
    """

    def __init__(self, vpn_interfaces: List[str], expect_vpn: bool) -> None:
        self._vpn_interfaces = vpn_interfaces
        self._expect_vpn = expect_vpn
        self._callback = None
        self._state = SystemState()
        self._lock = threading.Lock()

    def set_callback(self, cb) -> None:
        self._callback = cb

    @property
    def state(self) -> SystemState:
        with self._lock:
            return self._state

    def poll(self) -> None:
        """Run one poll cycle (call from GLib timer or background thread)."""
        ifaces = _get_interfaces()
        vpn_up = any(
            ifaces.get(v, InterfaceInfo(v, False)).up
            for v in self._vpn_interfaces
        )
        bat_pct, bat_chg = _get_battery()
        vol, muted = _get_volume()

        new_state = SystemState(
            interfaces=ifaces,
            vpn_up=vpn_up,
            battery_percent=bat_pct,
            battery_charging=bat_chg,
            volume_percent=vol,
            volume_muted=muted,
        )
        with self._lock:
            self._state = new_state

        if self._callback:
            try:
                from gi.repository import GLib
                GLib.idle_add(self._callback, new_state)
            except Exception:
                pass

    @property
    def expect_vpn(self) -> bool:
        return self._expect_vpn
