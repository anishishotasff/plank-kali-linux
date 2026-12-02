"""
desktop_parser.py — parse .desktop files from XDG application directories.

Reads /usr/share/applications and ~/.local/share/applications, groups entries
by their Categories field into the pentest-relevant groups defined below, and
returns structured data the app-launcher widget can render directly.
"""

from __future__ import annotations

import configparser
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Pentest category mapping
# Keys are the display group names shown in the launcher menu.
# Values are sets of XDG Categories substrings to match (case-insensitive).
# ---------------------------------------------------------------------------
CATEGORY_MAP: Dict[str, List[str]] = {
    "Information Gathering":    ["information-gathering", "recon"],
    "Vulnerability Analysis":   ["vulnerability-analysis", "vulnerability", "scanner"],
    "Exploitation":             ["exploitation", "exploit"],
    "Password Attacks":         ["password-attack", "password"],
    "Wireless":                 ["wireless"],
    "Sniffing & Spoofing":      ["sniffer", "spoofing", "sniffing"],
    "Reporting":                ["reporting"],
}
OTHER_GROUP = "Other"

# XDG application search paths
_DEFAULT_DIRS = [
    "/usr/share/applications",
    os.path.expanduser("~/.local/share/applications"),
]


@dataclass
class DesktopEntry:
    name: str
    exec_cmd: str
    icon: str
    categories: List[str] = field(default_factory=list)
    comment: str = ""
    no_display: bool = False
    terminal: bool = False
    path: str = ""  # source file path


def _strip_field_codes(cmd: str) -> str:
    """Remove %f, %F, %u, %U, etc. from Exec values."""
    return re.sub(r"\s*%[a-zA-Z]", "", cmd).strip()


def parse_desktop_file(filepath: str) -> Optional[DesktopEntry]:
    """
    Parse a single .desktop file and return a DesktopEntry, or None if the
    file is hidden, has Type != Application, or is otherwise unreadable.
    """
    parser = configparser.RawConfigParser(strict=False)
    parser.optionxform = str  # preserve key case

    try:
        parser.read(filepath, encoding="utf-8")
    except Exception:
        return None

    section = "Desktop Entry"
    if not parser.has_section(section):
        return None

    get = lambda key, fallback="": parser.get(section, key, fallback=fallback)  # noqa: E731

    if get("Type", "Application") != "Application":
        return None
    if get("NoDisplay", "false").lower() == "true":
        return None
    if get("Hidden", "false").lower() == "true":
        return None

    name = get("Name")
    exec_raw = get("Exec")
    if not name or not exec_raw:
        return None

    exec_cmd = _strip_field_codes(exec_raw)
    icon = get("Icon", "application-x-executable")
    comment = get("Comment", "")
    terminal = get("Terminal", "false").lower() == "true"

    cats_raw = get("Categories", "")
    categories = [c.strip() for c in cats_raw.split(";") if c.strip()]

    return DesktopEntry(
        name=name,
        exec_cmd=exec_cmd,
        icon=icon,
        categories=categories,
        comment=comment,
        terminal=terminal,
        path=filepath,
    )


def _assign_group(entry: DesktopEntry) -> str:
    """Return the display group name for a DesktopEntry."""
    cats_lower = {c.lower() for c in entry.categories}
    # Join all category strings for substring matching
    cats_str = ";".join(cats_lower)

    for group, keywords in CATEGORY_MAP.items():
        for kw in keywords:
            if kw in cats_str:
                return group
    return OTHER_GROUP


def load_applications(
    extra_dirs: Optional[List[str]] = None,
) -> Dict[str, List[DesktopEntry]]:
    """
    Scan XDG application directories and return a dict mapping group names to
    sorted lists of DesktopEntry objects.  The returned dict always contains
    all groups from CATEGORY_MAP plus OTHER_GROUP, even if empty.
    """
    search_dirs = list(_DEFAULT_DIRS)
    if extra_dirs:
        search_dirs.extend(extra_dirs)

    seen_names: set = set()
    groups: Dict[str, List[DesktopEntry]] = {g: [] for g in CATEGORY_MAP}
    groups[OTHER_GROUP] = []

    for directory in search_dirs:
        if not os.path.isdir(directory):
            continue
        for filename in sorted(os.listdir(directory)):
            if not filename.endswith(".desktop"):
                continue
            filepath = os.path.join(directory, filename)
            entry = parse_desktop_file(filepath)
            if entry is None:
                continue
            # Deduplicate by name (user entries override system entries)
            if entry.name in seen_names:
                continue
            seen_names.add(entry.name)
            group = _assign_group(entry)
            groups[group].append(entry)

    # Sort each group alphabetically
    for group in groups:
        groups[group].sort(key=lambda e: e.name.lower())

    return groups
