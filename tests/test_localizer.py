"""Translation catalogs and safe install/switch/restore smoke tests."""
import json
from pathlib import Path
import tempfile
import unittest

from cayenue_i18n import LANGS, apply, patch, read_files

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("ru", "fr", "de", "lb")


class CayenueI18nTests(unittest.TestCase):
    def test_all_catalogs_have_the_same_159_keys(self):
        catalogs = {
            language: json.loads((ROOT / "languages" / (language + ".json")).read_text(encoding="utf-8"))
            for language in LANGUAGES
        }
        original = set(catalogs["ru"])
        self.assertEqual(len(original), 159)
        for language, data in catalogs.items():
            with self.subTest(language=language):
                self.assertEqual(set(data), original)
                self.assertTrue(all(isinstance(value, str) and value for value in data.values()))

    def test_patcher_only_changes_safe_literal_labels(self):
        source = (b'from PyQt6.QtWidgets import QLabel, QPushButton\n'
                  b'label = QLabel("Camera")\n'
                  b'action = QPushButton("Start All")\n'
                  b'other = QLabel(f"Camera - {camera_name}")\n')
        for language in LANGUAGES:
            translations = json.loads((ROOT / "languages" / (language + ".json")).read_text(encoding="utf-8"))
            updated, count = patch(source, translations)
            self.assertIn(b'QPushButton("Start All")', updated)
            self.assertIn(b'QLabel(f"Camera - {camera_name}")', updated)
            self.assertEqual(count, 1)
            self.assertNotEqual(updated, source)

    def test_switch_and_restore_without_touching_data_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            installed = Path(temporary) / "venv/lib/python3.14/site-packages/cayenue"
            installed.mkdir(parents=True)
            source = b'from PyQt6.QtWidgets import QLabel\nwidget = QLabel("Camera")\n'
            (installed / "main.py").write_bytes(source)
            (installed / "camera_settings.json").write_text('{"camera":"test"}')
            for language in (*LANGUAGES, "en"):
                apply(language, installed)
                self.assertEqual((installed / "camera_settings.json").read_text(), '{"camera":"test"}')
            self.assertEqual((installed / "main.py").read_bytes(), source)


if __name__ == "__main__":
    unittest.main()
