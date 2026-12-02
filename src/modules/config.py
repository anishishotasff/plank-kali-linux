"""
config.py — load and validate kali-taskbar configuration from a TOML file.

Falls back to built-in defaults for every missing key so the bar always starts
even on a fresh install with no config file present.
"""

from __future__ import annotations

import os
import copy
from typing import Any, Dict

# tomllib is stdlib in Python 3.11+; fall back to tomli for 3.9/3.10
try:
    import tomllib  # type: ignore
except ImportError:
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore


# ---------------------------------------------------------------------------
# Built-in defaults
# ---------------------------------------------------------------------------
_DEFAULTS: Dict[str, Any] = {
    "bar": {
        "height": 32,
        "position": "top",          # "top" or "bottom"
        "monitor": 0,               # 0 = primary
        "poll_interval_ms": 2000,
    },
    "theme": {
        "bg":          "#1a1a2e",
        "fg":          "#e0e0e0",
        "border":      "#2d2d44",
        "hover_bg":    "#2d2d44",
        "active_bg":   "#4a90d9",
        "active_fg":   "#ffffff",
        "accent":      "#4a90d9",
        "warning":     "#ff6b6b",
        "success":     "#51cf66",
        "font_family": "DejaVu Sans",
        "font_size":   11,
    },
    "clock": {
        "format":   "%H:%M:%S",
        "timezone": "",             # empty = local time
        "show_date_tooltip": True,
    },
    "network": {
        "interfaces": ["eth0", "wlan0", "tun0"],
        "vpn_interfaces": ["tun0", "wg0"],
        "expect_vpn": False,        # set True to show warning when VPN is down
    },
    "pinned": [
        {"name": "Terminal",    "command": "xfce4-terminal", "icon": "utilities-terminal"},
        {"name": "Nmap",        "command": "xfce4-terminal -e nmap", "icon": "network-wired"},
        {"name": "Burp Suite",  "command": "burpsuite",      "icon": "applications-internet"},
        {"name": "Wireshark",   "command": "wireshark",      "icon": "wireshark"},
        {"name": "Metasploit",  "command": "xfce4-terminal -e msfconsole", "icon": "applications-system"},
        {"name": "Gobuster",    "command": "xfce4-terminal -e gobuster",   "icon": "system-search"},
    ],
    "listener": {
        "default_port": 4444,
        "terminal_command": "xfce4-terminal -e",
    },
    "clipboard": {
        "enabled": True,
        "max_entries": 20,
    },
    "quick_actions": {
        "confirm_reboot":   True,
        "confirm_shutdown": True,
        "lock_command":     "xflock4",
        "suspend_command":  "systemctl suspend",
        "logout_command":   "xfce4-session-logout --logout",
        "reboot_command":   "systemctl reboot",
        "shutdown_command": "systemctl poweroff",
    },
}


def _deep_merge(base: Dict, override: Dict) -> Dict:
    """Recursively merge *override* into a copy of *base*."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class Config:
    """Parsed configuration, accessible as attribute namespaces."""

    def __init__(self, path: str) -> None:
        self._path = path
        self._data: Dict[str, Any] = copy.deepcopy(_DEFAULTS)
        self._load()

    # ------------------------------------------------------------------
    # Public attribute shortcuts
    # ------------------------------------------------------------------
    @property
    def bar(self) -> Dict:
        return self._data["bar"]

    @property
    def theme(self) -> Dict:
        return self._data["theme"]

    @property
    def clock(self) -> Dict:
        return self._data["clock"]

    @property
    def network(self) -> Dict:
        return self._data["network"]

    @property
    def pinned(self) -> list:
        return self._data["pinned"]

    @property
    def listener(self) -> Dict:
        return self._data["listener"]

    @property
    def clipboard(self) -> Dict:
        return self._data["clipboard"]

    @property
    def quick_actions(self) -> Dict:
        return self._data["quick_actions"]

    @property
    def raw(self) -> Dict:
        return self._data

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load(self) -> None:
        if not os.path.exists(self._path):
            return  # use defaults silently

        if tomllib is None:
            print(
                f"[kali-taskbar] WARNING: neither tomllib nor tomli is available. "
                f"Config file {self._path} will not be read. "
                f"Install tomli: pip install tomli"
            )
            return

        try:
            with open(self._path, "rb") as fh:
                user_data = tomllib.load(fh)
            self._data = _deep_merge(_DEFAULTS, user_data)
        except Exception as exc:  # noqa: BLE001
            print(f"[kali-taskbar] WARNING: failed to parse config: {exc}")
            # keep defaults

    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        return self._data.get(section, {}).get(key, fallback)
