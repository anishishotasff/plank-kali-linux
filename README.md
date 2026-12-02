# kali-taskbar

A lightweight, keyboard-friendly taskbar designed for Kali Linux penetration-testing workflows.

Built with **Python 3 + GTK 3 (PyGObject)** — no Electron, no Rust, no extra compositor required.

---

## Features

| Widget | Description |
|---|---|
| **App Launcher** | Categorised menu of all installed `.desktop` apps, grouped by pentest discipline |
| **Quick Launch** | Pinned tool buttons (nmap, Burp, Wireshark, Metasploit, …) — configurable |
| **Window List** | Open windows with icons and titles; click to focus; active window highlighted |
| **Workspace Switcher** | Numbered indicators for all virtual desktops; click to switch |
| **Network Indicator** | Shows active interface names; hover for per-interface IPs |
| **VPN Status** | Green lock when tun0/wg0 is up; orange warning when `expect_vpn = true` and VPN is down |
| **Battery** | Percentage and charging state (hidden on desktops without a battery) |
| **Volume** | Current default-sink volume via PulseAudio (pactl) with ALSA fallback |
| **Clock** | 24-hour format, configurable timezone; hover for full date + UTC time |
| **Quick Actions** | Lock, Suspend, Logout, Reboot *(confirm)*, Shutdown *(confirm)* |
| **Start Listener** | Prompts for a port, opens `nc -lvnp <port>` in a new terminal tab |
| **Clipboard History** | Tracks clipboard changes, pop-up menu to restore any recent entry |

---

## Requirements

- Kali Linux 2024.x or later (Debian-based)
- X11 session (XWayland works; native Wayland loses strut reservation — see [Wayland note](#wayland-note))
- Python 3.9+

---

## Installation

### Quick install

```bash
git clone https://github.com/youruser/kali-taskbar
cd kali-taskbar
bash setup.sh
```

`setup.sh` will:

1. Install system packages via `sudo apt-get` (announced before it runs `sudo`).
2. Install Python packages at user level (`~/.local`) — **no root needed**.
3. Copy the bar source to `~/.local/share/kali-taskbar/`.
4. Write a launcher script at `~/.local/bin/kali-taskbar`.
5. Copy the default config to `~/.config/kali-taskbar/config.toml` (only if no config exists yet).
6. Install an XFCE autostart `.desktop` file at `~/.config/autostart/kali-taskbar.desktop`.

### Manual dependency install

If you prefer to install dependencies yourself:

```bash
# System packages
sudo apt-get install -y \
    python3 python3-gi python3-gi-cairo \
    gir1.2-gtk-3.0 gir1.2-gdk-3.0 \
    python3-xlib wmctrl python3-pip

# Python packages (user-level, no sudo)
pip install --user ewmh          # EWMH window state
pip install --user tomli         # only needed on Python < 3.11
```

### Running without installation

```bash
cd kali-taskbar
python3 src/main.py
```

The bar looks for its config at `~/.config/kali-taskbar/config.toml` by default.
Override with the environment variable:

```bash
KALI_TASKBAR_CONFIG=/path/to/config.toml python3 src/main.py
```

---

## Autostart with XFCE

The installer writes `~/.config/autostart/kali-taskbar.desktop` automatically.

To configure it manually in the XFCE GUI:

1. Open **Session and Startup** (`xfce4-session-settings`).
2. Click the **Application Autostart** tab.
3. Click **Add**.
4. Set **Name** to `Kali Taskbar` and **Command** to `~/.local/bin/kali-taskbar`.
5. Click **OK** and close the dialog.

The bar will start on next login.

### Disabling XFCE's built-in panel first

If you want kali-taskbar to be your only panel, right-click the XFCE panel → **Panel** → **Panel Preferences** → select the panel → **Delete Panel**.

---

## Editing the config

The config file lives at:

```
~/.config/kali-taskbar/config.toml
```

An annotated copy of every available option is in `config.toml` in this repository. Key sections:

### Bar geometry

```toml
[bar]
height           = 32      # pixels
position         = "top"   # or "bottom"
monitor          = 0       # 0 = primary display
poll_interval_ms = 2000    # refresh rate in ms
```

### Theme (colours + font)

```toml
[theme]
bg          = "#1a1a2e"
fg          = "#e0e0e0"
accent      = "#4a90d9"
warning     = "#ff6b6b"
success     = "#51cf66"
font_family = "DejaVu Sans"
font_size   = 11
```

### Pinned tools

Add or remove `[[pinned]]` blocks — each needs `name`, `command`, and `icon`:

```toml
[[pinned]]
name    = "Nessus"
command = "firefox https://localhost:8834"
icon    = "applications-internet"
```

`icon` is a freedesktop icon name checked against your current GTK icon theme.
Run `gtk3-icon-browser` to browse available names.

### Clock timezone

```toml
[clock]
format   = "%H:%M:%S"
timezone = "UTC"           # any IANA name, or "" for local time
```

### VPN warning

```toml
[network]
vpn_interfaces = ["tun0", "wg0"]
expect_vpn     = true      # show orange warning when no VPN is up
```

### Netcat listener defaults

```toml
[listener]
default_port     = 4444
terminal_command = "xfce4-terminal -e"   # or "gnome-terminal -- bash -c"
```

---

## Running the tests

```bash
# From the project root
python -m pytest tests/ -v
```

The tests cover the config parser and the `.desktop` file parser. They run without
a display server and without GTK, so they work in CI.

---

## Project structure

```
kali-taskbar/
├── config.toml                     # annotated example config
├── setup.sh                        # dependency installer + file copier
├── README.md
├── src/
│   ├── main.py                     # entry point; CSS injection; Config load
│   └── modules/
│       ├── __init__.py
│       ├── config.py               # TOML config loader with deep-merge defaults
│       ├── desktop_parser.py       # .desktop file parser + category grouper
│       ├── system_monitor.py       # network/battery/volume polling (off main thread)
│       ├── taskbar_window.py       # top-level GTK window; layout; poll timer
│       ├── window_manager.py       # EWMH window/workspace queries
│       └── widgets/
│           ├── __init__.py
│           ├── app_launcher.py     # categorised app menu
│           ├── clipboard_indicator.py  # clipboard history pop-up
│           ├── clock_widget.py     # 24-hour clock with UTC tooltip
│           ├── listener_button.py  # nc -lvnp launcher with port dialog
│           ├── quick_actions.py    # lock/suspend/logout/reboot/shutdown menu
│           ├── quick_launch.py     # pinned tool icon buttons
│           ├── system_tray.py      # net/VPN/battery/volume labels
│           ├── window_list.py      # open-window button strip
│           └── workspace_switcher.py  # numbered workspace buttons
├── tests/
│   ├── __init__.py
│   ├── test_config.py              # 20 unit tests for Config + _deep_merge
│   └── test_desktop_parser.py      # 24 unit tests for .desktop parser + grouper
└── assets/
    └── icons/                      # place custom PNG icons here if needed
```

---

## Wayland note

GTK 3 runs under **XWayland** on Wayland compositors, so the bar displays correctly.
However, `_NET_WM_STRUT` (which reserves screen space so windows do not appear behind
the bar) is an X11 protocol and is ignored by native Wayland compositors.
Under a pure Wayland session the bar may float over application windows rather than
pushing them down.

Full Wayland support requires porting to GTK 4 + the `wlr-layer-shell` protocol,
which is out of scope for this implementation.

---

## Assumptions and known limitations

### Assumptions made

1. **XFCE is the primary target** — commands like `xfce4-terminal`, `xflock4`, and
   `xfce4-session-logout` are used as defaults. GNOME users should update `config.toml`
   to use `gnome-terminal`, `gnome-screensaver-command -l`, and `gnome-session-quit`.

2. **X11 session** — the EWMH window list and `_NET_WM_STRUT` reservation both depend
   on X11. The bar starts under Wayland/XWayland but strut reservation is silently skipped.

3. **systemd / logind** — `systemctl reboot`, `systemctl poweroff`, and
   `systemctl suspend` are used for power actions. These work without root on a standard
   Kali install because logind grants seat0 users permission to call them.

4. **PulseAudio or PipeWire-pulse** — volume is queried via `pactl`; ALSA (`amixer`) is
   the fallback. If neither is present, the volume indicator is hidden rather than erroring.

5. **Icon names** — pinned tool icons reference freedesktop icon names. If a name is not
   found in the current GTK icon theme the bar falls back to `application-x-executable`
   silently — it does not crash.

6. **Deduplication by display name** — if two `.desktop` files declare the same `Name=`,
   only the first one found is shown (user entries in `~/.local/share/applications`
   take precedence over system entries in `/usr/share/applications` because they are
   scanned second and checked before insertion).

### Features not fully implemented

| Feature | Status | Reason |
|---|---|---|
| Native system tray (StatusNotifierItem / XEmbed) | Not implemented | Requires libappindicator3 or a StatusNotifierWatcher; the complexity warrants a separate module. The existing tray widget shows the most critical indicators (net/VPN/battery/vol) directly as GTK labels. |
| Notification counter | Not implemented | Requires a DBus listener on `org.freedesktop.Notifications`. Skeleton would add ~150 lines; left as a documented extension point. |
| GTK icon for every Kali tool | Partial | Many Kali tools lack freedesktop-compliant icon names; the bar falls back gracefully. Installing `kali-menu` package improves coverage. |
| Wayland layer shell | Not implemented | Requires GTK 4 + `wlr-layer-shell`; out of scope for a GTK 3 bar. |
| Multi-monitor per-monitor window filtering | Not implemented | Windows are shown globally rather than filtered by monitor; straightforward to add with `_NET_WM_FULLSCREEN_MONITORS`. |
#   p l a n k - k a l i - l i n u x  
 