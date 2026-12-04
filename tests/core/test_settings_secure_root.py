import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch


ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.artifacts import settingsSecure  # noqa: E402


WRAPPED_SETTINGS = '''<?xml version="1.0" encoding="utf-8"?>
<settings version="1">
  <setting id="1" name="inside" value="a&amp;b" package="android" />
</settings>
<setting id="2" name="outside" value="stray" package="android" />
'''

PLAIN_SETTINGS = '''<?xml version="1.0" encoding="utf-8"?>
<settings version="1">
  <setting id="1" name="inside" value="a" package="android" />
</settings>
'''

MULTI_ROOT = ('<root><settings version="1">'
              '<setting id="1" name="inside" value="a" package="android" />'
              '</settings>'
              '<setting id="2" name="outside" value="stray" package="android" />'
              '</root>')


class TestParseSettingsRoot(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp(prefix='aleapp_settings_root_'))

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _write(self, text):
        path = self.test_dir / 'settings_secure.xml'
        path.write_text(text, encoding='utf-8')
        return str(path)

    @staticmethod
    def _names(root):
        return [setting.get('name') for setting in root.iter('setting')]

    def test_wrapped_file_returns_the_first_settings_block(self):
        # The declaration is followed by two top-level elements, so a plain parse fails
        # and the repair pass wraps the text in one root, making the stray a sibling.
        root = settingsSecure.parse_settings_root(self._write(WRAPPED_SETTINGS))
        self.assertEqual(root.tag, 'settings')
        self.assertEqual(self._names(root), ['inside'])

    def test_well_formed_settings_file_is_unchanged(self):
        root = settingsSecure.parse_settings_root(self._write(PLAIN_SETTINGS))
        self.assertEqual(root.tag, 'settings')
        self.assertEqual(self._names(root), ['inside'])

    def test_multi_root_wrapper_returns_the_first_settings_block(self):
        root = settingsSecure._first_settings_element(ET.fromstring(MULTI_ROOT))
        self.assertEqual(root.tag, 'settings')
        self.assertEqual(self._names(root), ['inside'])

    def test_root_without_a_settings_element_is_unchanged(self):
        root = settingsSecure._first_settings_element(
            ET.fromstring('<root><setting id="1" name="only" /></root>'))
        self.assertEqual(root.tag, 'root')
        self.assertEqual(self._names(root), ['only'])

    def test_abx_multi_root_returns_the_first_settings_block(self):
        tree = ET.ElementTree(ET.fromstring(MULTI_ROOT))
        with patch.object(settingsSecure, 'checkabx', return_value=True), \
                patch.object(settingsSecure, 'abxread', return_value=tree):
            root = settingsSecure.parse_settings_root(self._write(''))
        self.assertEqual(root.tag, 'settings')
        self.assertEqual(self._names(root), ['inside'])


if __name__ == '__main__':
    unittest.main()
