"""
test_desktop_parser.py — unit tests for the .desktop file parser.

Run with:  python -m pytest tests/test_desktop_parser.py -v
"""

import os
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from modules.desktop_parser import (
    parse_desktop_file,
    load_applications,
    _strip_field_codes,
    _assign_group,
    CATEGORY_MAP,
    OTHER_GROUP,
    DesktopEntry,
)


# ---------------------------------------------------------------------------
# Field-code stripping
# ---------------------------------------------------------------------------
class TestStripFieldCodes(unittest.TestCase):
    def test_remove_percent_u(self):
        self.assertEqual(_strip_field_codes("firefox %u"), "firefox")

    def test_remove_percent_F(self):
        self.assertEqual(_strip_field_codes("gimp %F"), "gimp")

    def test_no_field_codes(self):
        self.assertEqual(_strip_field_codes("nmap -sV"), "nmap -sV")

    def test_multiple_codes(self):
        self.assertEqual(_strip_field_codes("app %f %u %i"), "app")

    def test_mid_string_code(self):
        self.assertEqual(_strip_field_codes("gedit %f --new-window"), "gedit --new-window")


# ---------------------------------------------------------------------------
# parse_desktop_file
# ---------------------------------------------------------------------------
def _write_desktop(content: str) -> str:
    f = tempfile.NamedTemporaryFile(
        mode="w", suffix=".desktop", delete=False, encoding="utf-8"
    )
    f.write(textwrap.dedent(content))
    f.close()
    return f.name


class TestParseDesktopFile(unittest.TestCase):
    def test_basic_application(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=Wireshark
            Exec=wireshark %f
            Icon=wireshark
            Categories=Network;Sniffer;
        """)
        try:
            entry = parse_desktop_file(path)
            self.assertIsNotNone(entry)
            self.assertEqual(entry.name, "Wireshark")
            self.assertEqual(entry.exec_cmd, "wireshark")
            self.assertEqual(entry.icon, "wireshark")
            self.assertIn("Sniffer", entry.categories)
        finally:
            os.unlink(path)

    def test_nodisplay_returns_none(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=Hidden App
            Exec=hidden
            NoDisplay=true
        """)
        try:
            self.assertIsNone(parse_desktop_file(path))
        finally:
            os.unlink(path)

    def test_hidden_returns_none(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=Hidden
            Exec=thing
            Hidden=true
        """)
        try:
            self.assertIsNone(parse_desktop_file(path))
        finally:
            os.unlink(path)

    def test_non_application_type_returns_none(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Link
            Name=A Link
            URL=https://example.com
        """)
        try:
            self.assertIsNone(parse_desktop_file(path))
        finally:
            os.unlink(path)

    def test_missing_name_returns_none(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Exec=something
        """)
        try:
            self.assertIsNone(parse_desktop_file(path))
        finally:
            os.unlink(path)

    def test_missing_exec_returns_none(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=No Exec
        """)
        try:
            self.assertIsNone(parse_desktop_file(path))
        finally:
            os.unlink(path)

    def test_terminal_flag_parsed(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=Console App
            Exec=top
            Terminal=true
        """)
        try:
            entry = parse_desktop_file(path)
            self.assertIsNotNone(entry)
            self.assertTrue(entry.terminal)
        finally:
            os.unlink(path)

    def test_nonexistent_file(self):
        self.assertIsNone(parse_desktop_file("/nonexistent/file.desktop"))

    def test_comment_field_parsed(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=Tool
            Exec=tool
            Comment=A useful tool
        """)
        try:
            entry = parse_desktop_file(path)
            self.assertEqual(entry.comment, "A useful tool")
        finally:
            os.unlink(path)

    def test_categories_parsed_to_list(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=X
            Exec=x
            Categories=Utility;Security;
        """)
        try:
            entry = parse_desktop_file(path)
            self.assertIn("Utility", entry.categories)
            self.assertIn("Security", entry.categories)
        finally:
            os.unlink(path)

    def test_path_stored(self):
        path = _write_desktop("""
            [Desktop Entry]
            Type=Application
            Name=PathTest
            Exec=pathtest
        """)
        try:
            entry = parse_desktop_file(path)
            self.assertEqual(entry.path, path)
        finally:
            os.unlink(path)


# ---------------------------------------------------------------------------
# _assign_group
# ---------------------------------------------------------------------------
class TestAssignGroup(unittest.TestCase):
    def _entry(self, categories):
        return DesktopEntry(
            name="x", exec_cmd="x", icon="x", categories=categories
        )

    def test_sniffer_to_sniffing_spoofing(self):
        e = self._entry(["Network", "Sniffer"])
        self.assertEqual(_assign_group(e), "Sniffing & Spoofing")

    def test_exploitation(self):
        e = self._entry(["Exploitation"])
        self.assertEqual(_assign_group(e), "Exploitation")

    def test_password_attack(self):
        e = self._entry(["Password-Attack"])
        self.assertEqual(_assign_group(e), "Password Attacks")

    def test_wireless(self):
        e = self._entry(["Wireless", "Network"])
        self.assertEqual(_assign_group(e), "Wireless")

    def test_information_gathering(self):
        e = self._entry(["Information-Gathering"])
        self.assertEqual(_assign_group(e), "Information Gathering")

    def test_no_match_goes_to_other(self):
        e = self._entry(["Education", "Science"])
        self.assertEqual(_assign_group(e), OTHER_GROUP)

    def test_empty_categories_goes_to_other(self):
        e = self._entry([])
        self.assertEqual(_assign_group(e), OTHER_GROUP)


# ---------------------------------------------------------------------------
# load_applications with a temp directory
# ---------------------------------------------------------------------------
class TestLoadApplications(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def _write(self, filename: str, content: str) -> str:
        path = os.path.join(self._tmpdir, filename)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(textwrap.dedent(content))
        return path

    def test_all_groups_present(self):
        groups = load_applications(extra_dirs=[self._tmpdir])
        for group in list(CATEGORY_MAP.keys()) + [OTHER_GROUP]:
            self.assertIn(group, groups)

    def test_app_sorted_alphabetically(self):
        self._write("zzz.desktop", """
            [Desktop Entry]
            Type=Application
            Name=Zebra
            Exec=zebra
            Categories=Utility;
        """)
        self._write("aaa.desktop", """
            [Desktop Entry]
            Type=Application
            Name=Aardvark
            Exec=aardvark
            Categories=Utility;
        """)
        groups = load_applications(extra_dirs=[self._tmpdir])
        other = groups[OTHER_GROUP]
        names = [e.name for e in other]
        self.assertEqual(names, sorted(names, key=str.lower))

    def test_deduplication_by_name(self):
        for i in range(3):
            self._write(f"dup{i}.desktop", """
                [Desktop Entry]
                Type=Application
                Name=DuplicateApp
                Exec=dup
            """)
        groups = load_applications(extra_dirs=[self._tmpdir])
        all_entries = [e for group in groups.values() for e in group]
        names = [e.name for e in all_entries if e.name == "DuplicateApp"]
        self.assertEqual(len(names), 1)

    def test_exploitation_group_populated(self):
        self._write("exploit.desktop", """
            [Desktop Entry]
            Type=Application
            Name=ExploitTool
            Exec=exploit
            Categories=Exploitation;
        """)
        groups = load_applications(extra_dirs=[self._tmpdir])
        names = [e.name for e in groups["Exploitation"]]
        self.assertIn("ExploitTool", names)

    def test_nonexistent_dir_ignored(self):
        # Should not raise
        groups = load_applications(extra_dirs=["/nonexistent/path"])
        self.assertIsInstance(groups, dict)

    def test_hidden_app_excluded(self):
        self._write("hidden.desktop", """
            [Desktop Entry]
            Type=Application
            Name=HiddenApp
            Exec=hidden
            NoDisplay=true
        """)
        groups = load_applications(extra_dirs=[self._tmpdir])
        all_names = [e.name for group in groups.values() for e in group]
        self.assertNotIn("HiddenApp", all_names)


if __name__ == "__main__":
    unittest.main()
