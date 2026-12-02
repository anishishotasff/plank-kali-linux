#!/usr/bin/env bash
# =============================================================================
# setup.sh — install kali-taskbar and its dependencies
#
# IMPORTANT: this script uses sudo for the apt-get step only.
# It will prompt you for your password before installing packages.
# No other step requires root; the bar itself runs as a normal user.
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="${HOME}/.config/kali-taskbar"
INSTALL_DIR="${HOME}/.local/share/kali-taskbar"
BIN_DIR="${HOME}/.local/bin"
AUTOSTART_DIR="${HOME}/.config/autostart"

# Colour helpers
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()  { echo -e "${GREEN}[*]${NC} $*"; }
warn()  { echo -e "${YELLOW}[!]${NC} $*"; }
error() { echo -e "${RED}[✗]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# 1. System packages (requires sudo — announced upfront)
# ---------------------------------------------------------------------------
info "Installing system packages via apt-get (requires sudo)..."
echo "    Packages: python3 python3-gi python3-gi-cairo gir1.2-gtk-3.0"
echo "              gir1.2-gdk-3.0 python3-xlib wmctrl"
echo ""

sudo apt-get update -qq
sudo apt-get install -y \
    python3 \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gtk-3.0 \
    gir1.2-gdk-3.0 \
    python3-xlib \
    wmctrl \
    python3-pip

# ---------------------------------------------------------------------------
# 2. Python packages (user-level, no sudo)
# ---------------------------------------------------------------------------
info "Installing Python packages (user-level, no sudo)..."

# python-ewmh: EWMH window state queries
pip install --user --quiet ewmh

# tomli: TOML parser for Python < 3.11
PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PYTHON_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")
if [ "$PYTHON_MINOR" -lt 11 ]; then
    info "Python ${PYTHON_VERSION} detected — installing tomli for TOML support..."
    pip install --user --quiet tomli
else
    info "Python ${PYTHON_VERSION} has built-in tomllib — no extra TOML package needed."
fi

# ---------------------------------------------------------------------------
# 3. Copy application files
# ---------------------------------------------------------------------------
info "Installing kali-taskbar to ${INSTALL_DIR}..."
mkdir -p "${INSTALL_DIR}"
cp -r "${SCRIPT_DIR}/src/"* "${INSTALL_DIR}/"
cp -r "${SCRIPT_DIR}/assets" "${INSTALL_DIR}/"

# ---------------------------------------------------------------------------
# 4. Write launcher script
# ---------------------------------------------------------------------------
info "Creating launcher at ${BIN_DIR}/kali-taskbar..."
mkdir -p "${BIN_DIR}"
cat > "${BIN_DIR}/kali-taskbar" <<'LAUNCHER'
#!/usr/bin/env bash
# Launcher for kali-taskbar
exec python3 "${HOME}/.local/share/kali-taskbar/main.py" "$@"
LAUNCHER
chmod +x "${BIN_DIR}/kali-taskbar"

# Make sure ~/.local/bin is on PATH
if [[ ":${PATH}:" != *":${BIN_DIR}:"* ]]; then
    warn "${BIN_DIR} is not in PATH."
    warn "Add this line to ~/.bashrc or ~/.zshrc:"
    warn "    export PATH=\"\$HOME/.local/bin:\$PATH\""
fi

# ---------------------------------------------------------------------------
# 5. Install default config (do not overwrite existing)
# ---------------------------------------------------------------------------
if [ ! -f "${CONFIG_DIR}/config.toml" ]; then
    info "Installing default config to ${CONFIG_DIR}/config.toml..."
    mkdir -p "${CONFIG_DIR}"
    cp "${SCRIPT_DIR}/config.toml" "${CONFIG_DIR}/config.toml"
else
    info "Config already exists at ${CONFIG_DIR}/config.toml — not overwriting."
fi

# ---------------------------------------------------------------------------
# 6. XFCE autostart entry
# ---------------------------------------------------------------------------
info "Installing XFCE autostart entry..."
mkdir -p "${AUTOSTART_DIR}"
cat > "${AUTOSTART_DIR}/kali-taskbar.desktop" <<AUTOSTART
[Desktop Entry]
Type=Application
Name=Kali Taskbar
Comment=Custom penetration-testing taskbar
Exec=${BIN_DIR}/kali-taskbar
Icon=utilities-terminal
X-GNOME-Autostart-enabled=true
StartupNotify=false
Terminal=false
AUTOSTART

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
echo ""
info "Installation complete."
echo ""
echo "  Run now:        kali-taskbar"
echo "  Edit config:    ${CONFIG_DIR}/config.toml"
echo "  Autostart:      ${AUTOSTART_DIR}/kali-taskbar.desktop"
echo ""
echo "  Or add manually in XFCE: Session and Startup → Application Autostart"
echo "  → Add → Command: ${BIN_DIR}/kali-taskbar"
echo ""
warn "Reboot or log out and back in for autostart to take effect."
