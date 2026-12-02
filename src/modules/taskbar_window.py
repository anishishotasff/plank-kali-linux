"""
taskbar_window.py — the top-level GTK window that hosts all bar widgets.

Responsibilities:
  • Create a full-width, non-decorated window pinned to top/bottom of screen.
  • Use _NET_WM_STRUT to reserve screen space (X11 only).
  • Lay out all section widgets left-to-right.
  • Drive the poll timer that refreshes window list and system state.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from .config import Config
from .window_manager import WindowManager
from .system_monitor import SystemMonitor

# Widget imports
from .widgets.app_launcher import AppLauncherButton
from .widgets.quick_launch import QuickLaunchBar
from .widgets.window_list import WindowListWidget
from .widgets.workspace_switcher import WorkspaceSwitcherWidget
from .widgets.system_tray import SystemTrayWidget
from .widgets.clock_widget import ClockWidget
from .widgets.quick_actions import QuickActionsButton
from .widgets.listener_button import ListenerButton


class TaskbarWindow(Gtk.Window):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._wm = WindowManager()
        self._monitor = SystemMonitor(
            vpn_interfaces=config.network["vpn_interfaces"],
            expect_vpn=config.network["expect_vpn"],
        )
        self._monitor.set_callback(self._on_system_update)

        self._setup_window()
        self._build_layout()
        self._start_timers()

        # Initial data load
        self._wm.refresh()
        self._monitor.poll()
        self._refresh_window_list()

    # ------------------------------------------------------------------
    # Window setup
    # ------------------------------------------------------------------
    def _setup_window(self) -> None:
        self.set_name("taskbar")
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.stick()  # show on all workspaces

        screen = Gdk.Screen.get_default()
        monitor_idx = self._config.bar.get("monitor", 0)
        display = Gdk.Display.get_default()

        # GTK 3 monitor geometry
        try:
            mon = display.get_monitor(monitor_idx) or display.get_primary_monitor()
            geom = mon.get_geometry()
            self._screen_x = geom.x
            self._screen_y = geom.y
            self._screen_w = geom.width
            self._screen_h = geom.height
        except Exception:
            self._screen_x = 0
            self._screen_y = 0
            self._screen_w = screen.get_width()
            self._screen_h = screen.get_height()

        bar_h = self._config.bar["height"]
        self.set_default_size(self._screen_w, bar_h)
        self.resize(self._screen_w, bar_h)

        pos = self._config.bar.get("position", "top")
        x = self._screen_x
        y = self._screen_y if pos == "top" else self._screen_h - bar_h + self._screen_y
        self.move(x, y)

        # Reserve screen space after the window is realized
        self.connect("realize", lambda _: self._reserve_strut())

    def _reserve_strut(self) -> None:
        """Set _NET_WM_STRUT / _NET_WM_STRUT_PARTIAL to push desktop down."""
        try:
            import Xlib.display as Xdisplay  # type: ignore
            from Xlib import X  # type: ignore
            xdisplay = Xdisplay.Display()
            xwin = xdisplay.create_resource_object("window", self.get_window().get_xid())
            bar_h = self._config.bar["height"]
            pos = self._config.bar.get("position", "top")
            sx, sy, sw, sh = self._screen_x, self._screen_y, self._screen_w, self._screen_h

            if pos == "top":
                strut = [0, 0, sy + bar_h, 0]
                strut_partial = [
                    0, 0, sy + bar_h, 0,
                    0, 0, 0, 0,
                    sx, sx + sw, 0, 0,
                ]
            else:
                strut = [0, 0, 0, sh - (sy + sh) + bar_h]
                strut_partial = [
                    0, 0, 0, sh - (sy + sh) + bar_h,
                    0, 0, 0, 0,
                    0, 0,
                    sx, sx + sw,
                ]

            atom_strut = xdisplay.intern_atom("_NET_WM_STRUT")
            atom_partial = xdisplay.intern_atom("_NET_WM_STRUT_PARTIAL")
            xwin.change_property(atom_strut, xdisplay.intern_atom("CARDINAL"),
                                 32, strut, X.PropModeReplace)
            xwin.change_property(atom_partial, xdisplay.intern_atom("CARDINAL"),
                                 32, strut_partial, X.PropModeReplace)
            xdisplay.sync()
        except Exception:
            pass  # Wayland or missing Xlib — strut silently skipped

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        cfg = self._config
        self._outer_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self._outer_box.set_margin_start(4)
        self._outer_box.set_margin_end(4)
        self.add(self._outer_box)

        def sep():
            s = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
            s.set_margin_top(4)
            s.set_margin_bottom(4)
            return s

        # --- LEFT: launcher + quick-launch + workspace switcher ---
        self._app_launcher = AppLauncherButton(cfg)
        self._outer_box.pack_start(self._app_launcher, False, False, 0)
        self._outer_box.pack_start(sep(), False, False, 2)

        self._workspace_sw = WorkspaceSwitcherWidget(self._wm)
        self._outer_box.pack_start(self._workspace_sw, False, False, 0)
        self._outer_box.pack_start(sep(), False, False, 2)

        self._quick_launch = QuickLaunchBar(cfg)
        self._outer_box.pack_start(self._quick_launch, False, False, 0)
        self._outer_box.pack_start(sep(), False, False, 2)

        # --- CENTRE: window list (expands) ---
        self._window_list = WindowListWidget(self._wm, cfg)
        self._outer_box.pack_start(self._window_list, True, True, 0)

        # --- RIGHT: listener + tray + clock + quick actions ---
        self._outer_box.pack_end(sep(), False, False, 2)
        self._quick_actions = QuickActionsButton(cfg)
        self._outer_box.pack_end(self._quick_actions, False, False, 0)

        self._outer_box.pack_end(sep(), False, False, 2)
        self._clock = ClockWidget(cfg)
        self._outer_box.pack_end(self._clock, False, False, 0)

        self._outer_box.pack_end(sep(), False, False, 2)
        self._tray = SystemTrayWidget(self._monitor, cfg)
        self._outer_box.pack_end(self._tray, False, False, 0)

        self._outer_box.pack_end(sep(), False, False, 2)
        self._listener_btn = ListenerButton(cfg)
        self._outer_box.pack_end(self._listener_btn, False, False, 0)

    # ------------------------------------------------------------------
    # Timers
    # ------------------------------------------------------------------
    def _start_timers(self) -> None:
        interval = self._config.bar.get("poll_interval_ms", 2000)
        GLib.timeout_add(interval, self._poll)

    def _poll(self) -> bool:
        self._wm.refresh()
        self._monitor.poll()
        self._refresh_window_list()
        self._workspace_sw.refresh()
        return True  # keep timer alive

    def _refresh_window_list(self) -> None:
        self._window_list.refresh()

    def _on_system_update(self, state) -> None:
        self._tray.update(state)
