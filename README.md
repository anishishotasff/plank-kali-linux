<div align="center">

# 🐉 plank-kali-linux

**A custom taskbar built for Kali Linux penetration-testing workflows**

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![GTK](https://img.shields.io/badge/GTK-3.0-green?style=for-the-badge&logo=gnome&logoColor=white)](https://gtk.org)
[![Platform](https://img.shields.io/badge/Platform-Kali%20Linux-purple?style=for-the-badge&logo=kalilinux&logoColor=white)](https://kali.org)
[![License](https://img.shields.io/badge/License-MIT-red?style=for-the-badge)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-49%20passed-success?style=for-the-badge&logo=pytest&logoColor=white)](tests/)

<br/>

> A lightweight, keyboard-friendly taskbar for Kali Linux — purpose-built for red teamers, pentesters, and security researchers.  
> No Electron. No Rust. No bloat. Just Python 3 + GTK 3.

</div>

---

## 📸 Overview

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ ⌖ Apps │ 1 2 3 4 │ [⚡Nmap] [🔥Burp] [🦈Wire] [💀MSF] │  Firefox ● Terminal  │ 🔒VPN ⬡eth0 🔊85% 23:41:07 │ ⏻ │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
  Launcher  Workspaces   Quick-launch pins         Window list          Tray + Clock    Actions
```

Built with **Python 3 + GTK 3 (PyGObject)** — the native toolkit for XFCE and GNOME on Kali.  
Works on **X11** (full feature set) and **XWayland** (bar renders; strut reservation limited — see [Wayland note](#-wayland-note)).

---

## ✨ Features

### Core Widgets

| Widget | What it does |
|---|---|
| **⌖ App Launcher** | Full menu of installed apps grouped into 8 pentest categories, read from `.desktop` files |
| **⚡ Quick Launch** | Pinned tool icon buttons — fully configurable in `config.toml` |
| **🗂 Window List** | All open windows with icons and titles; click to focus; active window highlighted |
| **🔢 Workspace Switcher** | Numbered desktop indicators; click to switch |
| **🌐 Network Indicator** | Active interface names in the bar; hover to see per-interface IP addresses |
| **🔒 VPN Status** | Green lock when `tun0`/`wg0` is up; loud orange warning when VPN is expected but down |
| **🔋 Battery** | Percentage + charging state (auto-hidden on desktops with no battery) |
| **🔊 Volume** | PulseAudio default sink volume via `pactl`, ALSA fallback |
| **🕐 Clock** | 24-hour format, configurable timezone; hover reveals full date + UTC timestamp |
| **⏻ Quick Actions** | Lock · Suspend · Logout · Reboot · Shutdown — reboot/shutdown require confirmation |

### Pentest Extras

| Extra | What it does |
|---|---|
| **📡 Start Listener** | One click → port prompt → `nc -lvnp <port>` opens in a terminal. Essential for catch shells. |
| **📋 Clipboard History** | Tracks every clipboard change; pop-up menu to restore any recent entry |

### App Launcher Categories

Apps from `/usr/share/applications` and `~/.local/share/applications` are automatically sorted into:

```
Information Gathering  │  Vulnerability Analysis  │  Exploitation  │  Password Attacks
Wireless               │  Sniffing & Spoofing      │  Reporting      │  Other
```

---

## 📦 Requirements

| Requirement | Version |
|---|---|
| Kali Linux | 2024.x or later |
| Python | 3.9+ |
| Session | X11 (or XWayland) |
| Desktop | XFCE (default) · GNOME supported with minor config changes |

---

## 🚀 Installation

### One-command install

```bash
git clone https://github.com/anishishotasff/plank-kali-linux.git
cd plank-kali-linux
bash setup.sh
```

`setup.sh` will tell you **before** running `sudo`. Everything else installs to your home directory — the bar itself never needs root.

**What the script does:**

```
1. sudo apt-get install  →  system GTK / Python packages
2. pip install --user    →  python-ewmh, tomli (Python < 3.11 only)
3. Copy source           →  ~/.local/share/kali-taskbar/
4. Write launcher        →  ~/.local/bin/kali-taskbar
5. Copy default config   →  ~/.config/kali-taskbar/config.toml  (skipped if already exists)
6. Write autostart file  →  ~/.config/autostart/kali-taskbar.desktop
```

### Manual dependency install

```bash
# System packages
sudo apt-get install -y \
    python3 python3-gi python3-gi-cairo \
    gir1.2-gtk-3.0 gir1.2-gdk-3.0 \
    python3-xlib wmctrl python3-pip

# Python packages (no sudo)
pip install --user ewmh       # EWMH window queries
pip install --user tomli      # TOML parser — only needed on Python < 3.11
```

### Run without installing

```bash
git clone https://github.com/anishishotasff/plank-kali-linux.git
cd plank-kali-linux
python3 src/main.py
```

Override the config path:

```bash
KALI_TASKBAR_CONFIG=/path/to/my.toml python3 src/main.py
```

---

## ⚙️ Configuration

The config file lives at `~/.config/kali-taskbar/config.toml`.  
A fully annotated copy is [`config.toml`](config.toml) in this repo.

### Bar geometry

```toml
[bar]
height           = 32       # pixels
position         = "top"    # "top" or "bottom"
monitor          = 0        # 0 = primary display
poll_interval_ms = 2000     # refresh rate
```

### Dark theme (default)

```toml
[theme]
bg          = "#1a1a2e"   # deep navy — matches Kali's default GTK theme
fg          = "#e0e0e0"
accent      = "#4a90d9"   # active workspace / window highlight
warning     = "#ff6b6b"   # VPN-down alert
success     = "#51cf66"   # VPN-up indicator
font_family = "DejaVu Sans"
font_size   = 11
```

### Pinning your tools

Add a `[[pinned]]` block per tool — order in the file = order in the bar:

```toml
[[pinned]]
name    = "Nessus"
command = "firefox https://localhost:8834"
icon    = "applications-internet"

[[pinned]]
name    = "CrackMapExec"
command = "xfce4-terminal -e 'bash -c \"cme; exec bash\"'"
icon    = "utilities-terminal"
```

Run `gtk3-icon-browser` to find valid icon names.

### Clock + UTC tooltip

```toml
[clock]
format            = "%H:%M:%S"
timezone          = "UTC"          # any IANA name, or "" for local time
show_date_tooltip = true           # hover → full date + UTC time
```

Hovering the clock shows:
```
Monday, 02 December 2026
Local: 23:41:07 UTC
UTC:   2026-12-02 23:41:07 UTC
```

### VPN warning

```toml
[network]
vpn_interfaces = ["tun0", "wg0"]
expect_vpn     = true    # ⚠ NO VPN banner when no tunnel is up
```

### Netcat listener

```toml
[listener]
default_port     = 4444
terminal_command = "xfce4-terminal -e"
```

---

## 🔄 Autostart with XFCE

`setup.sh` writes the autostart entry automatically.  
To add it manually:

**GUI:**
1. Open **Session and Startup** → **Application Autostart** → **Add**
2. Name: `Kali Taskbar`  · Command: `~/.local/bin/kali-taskbar`

**Or drop a file:**
```bash
cat > ~/.config/autostart/kali-taskbar.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=Kali Taskbar
Exec=/home/$USER/.local/bin/kali-taskbar
X-GNOME-Autostart-enabled=true
EOF
```

**Replace XFCE's default panel:**  
Right-click the XFCE panel → **Panel** → **Panel Preferences** → select the panel → **Delete Panel**.

---

## 🧪 Tests

```bash
python -m pytest tests/ -v
```

```
tests/test_config.py          20 passed   — Config loader, deep-merge, TOML parsing
tests/test_desktop_parser.py  29 passed   — .desktop parser, field-code stripping, grouping
─────────────────────────────────────────
49 passed in 0.36s
```

Tests run with no display server and no GTK — safe for CI.

---

## 🗂 Project Structure

```
plank-kali-linux/
│
├── 📄 config.toml                   Annotated example config
├── 📄 setup.sh                      Installer script
├── 📄 README.md
│
├── 📁 src/
│   ├── main.py                      Entry point · CSS injection · Gtk.main()
│   └── modules/
│       ├── config.py                TOML loader with deep-merge defaults
│       ├── desktop_parser.py        .desktop parser + pentest category grouper
│       ├── system_monitor.py        Network / battery / volume polling
│       ├── taskbar_window.py        Root GTK window · layout · poll timer
│       ├── window_manager.py        EWMH window & workspace state
│       └── widgets/
│           ├── app_launcher.py      Categorised application menu
│           ├── clipboard_indicator.py  Clipboard history pop-up
│           ├── clock_widget.py      24-hour clock · UTC tooltip
│           ├── listener_button.py   nc -lvnp launcher with port dialog
│           ├── quick_actions.py     Lock / suspend / logout / reboot / shutdown
│           ├── quick_launch.py      Pinned tool icon buttons
│           ├── system_tray.py       Net · VPN · battery · volume indicators
│           ├── window_list.py       Open-window button strip
│           └── workspace_switcher.py  Numbered workspace buttons
│
└── 📁 tests/
    ├── test_config.py               20 unit tests
    └── test_desktop_parser.py       29 unit tests
```

---

## 🌊 Wayland Note

The bar runs under **XWayland** on Wayland compositors and displays correctly.  
However, `_NET_WM_STRUT` — the X11 protocol that tells the compositor to reserve screen space for a panel — is not honoured by native Wayland compositors. Under a pure Wayland session the bar may float over windows instead of pushing them down.

Full Wayland support requires GTK 4 + `wlr-layer-shell`, which is out of scope here.

---

## 🔧 GNOME Compatibility

The bar works on GNOME. Update these three defaults in `config.toml`:

```toml
[quick_actions]
lock_command   = "gnome-screensaver-command -l"
logout_command = "gnome-session-quit --logout"

[[pinned]]
name    = "Terminal"
command = "gnome-terminal"
icon    = "utilities-terminal"
```

---

## ⚠️ Known Limitations

| Area | Detail |
|---|---|
| **Native system tray** | StatusNotifierItem / XEmbed tray icons not implemented. Critical status (net/VPN/battery/vol) is shown as GTK labels directly. |
| **Notification counter** | Needs a DBus listener on `org.freedesktop.Notifications` — not yet implemented. |
| **Wayland strut** | Screen-space reservation only works on X11 (see above). |
| **Multi-monitor window filter** | Windows shown globally across all monitors. Per-monitor filtering via `_NET_WM_FULLSCREEN_MONITORS` is a straightforward addition. |
| **Kali tool icons** | Many Kali tools lack freedesktop icon names. The bar falls back to a generic icon silently. Install `kali-menu` for better coverage. |

---

## 🤝 Contributing

Pull requests are welcome. For large changes, open an issue first to discuss the approach.

```bash
# Run tests before submitting
python -m pytest tests/ -v
```

---

## 📜 License

MIT — do whatever you want, attribution appreciated.

---

<div align="center">

**Built for the red team. Runs on the dark side.**

⭐ Star this repo if it saves you time on an engagement.

</div>
