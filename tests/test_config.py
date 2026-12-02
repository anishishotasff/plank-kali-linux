"""
test_config.py — unit tests for the Config class and TOML parser.

Run with:  python -m pytest tests/test_config.py -v
"""

import os
import sys
import tempfile
import textwrap
import unittest

# Allow importing from src without installation
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from modules.config import Config, _deep_merge, _DEFAULTS


# ---------------------------------------------------------------------------
# _deep_merge
# ---------------------------------------------------------------------------
class TestDeepMerge(unittest.TestCase):
    def test_shallow_override(self):
        base = {"a": 1, "b": 2}
        override = {"b": 99}
        result = _deep_merge(base, override)
        self.assertEqual(result["a"], 1)
        self.assertEqual(result["b"], 99)

    def test_nested_merge(self):
        base = {"bar": {"height": 32, "position": "top"}}
        override = {"bar": {"height": 40}}
        result = _deep_merge(base, override)
        self.assertEqual(result["bar"]["height"], 40)
        self.assertEqual(result["bar"]["position"], "top")  # preserved

    def test_base_not_mutated(self):
        import copy
        base = {"x": {"y": 1}}
        original = copy.deepcopy(base)
        _deep_merge(base, {"x": {"y": 2}})
        self.assertEqual(base, original)

    def test_new_key_added(self):
        base = {"a": 1}
        override = {"b": 2}
        result = _deep_merge(base, override)
        self.assertIn("b", result)

    def test_list_replaced_not_merged(self):
        base = {"pinned": [{"name": "A"}]}
        override = {"pinned": [{"name": "B"}, {"name": "C"}]}
        result = _deep_merge(base, override)
        self.assertEqual(len(result["pinned"]), 2)
        self.assertEqual(result["pinned"][0]["name"], "B")


# ---------------------------------------------------------------------------
# Config with no file
# ---------------------------------------------------------------------------
class TestConfigDefaults(unittest.TestCase):
    def setUp(self):
        self.cfg = Config("/nonexistent/path/config.toml")

    def test_bar_height_default(self):
        self.assertEqual(self.cfg.bar["height"], 32)

    def test_theme_bg_default(self):
        self.assertEqual(self.cfg.theme["bg"], "#1a1a2e")

    def test_clock_format_default(self):
        self.assertEqual(self.cfg.clock["format"], "%H:%M:%S")

    def test_pinned_is_list(self):
        self.assertIsInstance(self.cfg.pinned, list)

    def test_network_vpn_interfaces(self):
        self.assertIn("tun0", self.cfg.network["vpn_interfaces"])

    def test_get_fallback(self):
        val = self.cfg.get("nonexistent_section", "some_key", fallback="default")
        self.assertEqual(val, "default")

    def test_quick_actions_has_lock(self):
        self.assertIn("lock_command", self.cfg.quick_actions)


# ---------------------------------------------------------------------------
# Config loaded from a TOML file
# ---------------------------------------------------------------------------
class TestConfigFromFile(unittest.TestCase):
    def _write_toml(self, content: str) -> str:
        """Write content to a temp file and return its path."""
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".toml", delete=False, encoding="utf-8"
        )
        f.write(textwrap.dedent(content))
        f.close()
        return f.name

    def tearDown(self):
        # clean up any temp files created
        pass

    def test_override_bar_height(self):
        path = self._write_toml("""
            [bar]
            height = 48
        """)
        try:
            cfg = Config(path)
            self.assertEqual(cfg.bar["height"], 48)
            # position should still be default
            self.assertEqual(cfg.bar["position"], "top")
        finally:
            os.unlink(path)

    def test_override_theme_bg(self):
        path = self._write_toml("""
            [theme]
            bg = "#000000"
        """)
        try:
            cfg = Config(path)
            self.assertEqual(cfg.theme["bg"], "#000000")
            # Other theme keys preserved
            self.assertEqual(cfg.theme["fg"], "#e0e0e0")
        finally:
            os.unlink(path)

    def test_override_clock_timezone(self):
        path = self._write_toml("""
            [clock]
            timezone = "UTC"
        """)
        try:
            cfg = Config(path)
            self.assertEqual(cfg.clock["timezone"], "UTC")
        finally:
            os.unlink(path)

    def test_override_pinned_list(self):
        path = self._write_toml("""
            [[pinned]]
            name = "Firefox"
            command = "firefox"
            icon = "firefox"
        """)
        try:
            cfg = Config(path)
            self.assertEqual(len(cfg.pinned), 1)
            self.assertEqual(cfg.pinned[0]["name"], "Firefox")
        finally:
            os.unlink(path)

    def test_override_expect_vpn(self):
        path = self._write_toml("""
            [network]
            expect_vpn = true
        """)
        try:
            cfg = Config(path)
            self.assertTrue(cfg.network["expect_vpn"])
        finally:
            os.unlink(path)

    def test_invalid_toml_falls_back_to_defaults(self):
        path = self._write_toml("this is not [ valid toml !!!")
        try:
            cfg = Config(path)
            # Should fall back to defaults without raising
            self.assertEqual(cfg.bar["height"], 32)
        finally:
            os.unlink(path)

    def test_empty_file_uses_defaults(self):
        path = self._write_toml("")
        try:
            cfg = Config(path)
            self.assertEqual(cfg.bar["height"], 32)
        finally:
            os.unlink(path)

    def test_partial_theme_preserves_others(self):
        path = self._write_toml("""
            [theme]
            accent = "#ff0000"
        """)
        try:
            cfg = Config(path)
            self.assertEqual(cfg.theme["accent"], "#ff0000")
            self.assertEqual(cfg.theme["warning"], "#ff6b6b")  # default preserved
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
