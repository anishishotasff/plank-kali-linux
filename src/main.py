# =============================================================================
# kali-taskbar — main entry point
#
# Implementation choice: Python 3 + GTK 3 (PyGObject)
#
# Rationale: GTK 3 is the native toolkit for both XFCE and GNOME on Kali Linux.
# PyGObject ships with Kali by default (python3-gi), so the dependency footprint
# is minimal. Polybar/Waybar would require extra packages, produce opaque config
# DSLs, and lack the Python-native scripting needed for the pentest-specific
# features (VPN detection, listener launcher, .desktop parsing). GTK 3 gives us
# a proper window manager dock, real tray icons via libappindicator3, and full
# control over layout — with zero X11/Wayland portability surprises on Kali 2024.
#
# Wayland note: GTK 3 runs under XWayland on Wayland compositors, so the bar
# remains functional, but _NET_WM_STRUT reservation (reserving screen space)
# only works reliably on X11. Under a native Wayland session the bar may float
# over windows rather than pushing them down. For full Wayland support, porting
# to GTK 4 + wlr-layer-shell would be required.
# =============================================================================

import sys
import os
import signal
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

# Allow running from the project root without installation
sys.path.insert(0, os.path.dirname(__file__))

from modules.config import Config
from modules.taskbar_window import TaskbarWindow


def main() -> None:
    # Honour SIGINT (Ctrl-C in a terminal) gracefully
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())

    config_path = os.environ.get(
        "KALI_TASKBAR_CONFIG",
        os.path.expanduser("~/.config/kali-taskbar/config.toml"),
    )
    config = Config(config_path)

    # Apply CSS theme before any widgets are realised
    css_provider = Gtk.CssProvider()
    css = _build_css(config)
    css_provider.load_from_data(css.encode())
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        css_provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )

    win = TaskbarWindow(config)
    win.show_all()

    Gtk.main()


def _build_css(config: "Config") -> str:
    t = config.theme
    return f"""
    * {{
        font-family: {t['font_family']};
        font-size: {t['font_size']}px;
        color: {t['fg']};
    }}
    window#taskbar {{
        background-color: {t['bg']};
        border-bottom: 1px solid {t['border']};
    }}
    button {{
        background: transparent;
        border: none;
        padding: 2px 6px;
        border-radius: 4px;
    }}
    button:hover {{
        background-color: {t['hover_bg']};
    }}
    button.active-window {{
        background-color: {t['active_bg']};
        color: {t['active_fg']};
    }}
    button.active-workspace {{
        background-color: {t['accent']};
        color: {t['bg']};
        font-weight: bold;
    }}
    button.workspace {{
        min-width: 28px;
        min-height: 24px;
    }}
    label.clock {{
        font-weight: bold;
        letter-spacing: 0.5px;
        padding: 0 8px;
    }}
    label.vpn-warning {{
        color: {t['warning']};
        font-weight: bold;
    }}
    label.vpn-ok {{
        color: {t['success']};
    }}
    separator {{
        color: {t['border']};
        min-width: 1px;
        margin: 4px 2px;
    }}
    #quick-launch button {{
        padding: 2px 4px;
    }}
    """


if __name__ == "__main__":
    main()
