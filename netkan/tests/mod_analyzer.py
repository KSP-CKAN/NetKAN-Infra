# pylint: disable-all
# flake8: noqa

import io
from unittest import TestCase, mock
from zipfile import ZipFile

from netkan.mod_analyzer import ModAnalyzer


class TestModAnalyzer(TestCase):

    @staticmethod
    def analyze(ident, files, backslashes=False):
        data = io.BytesIO()
        with ZipFile(data, 'w') as zip_file:
            for name, contents in files.items():
                zip_file.writestr(name.replace('/', '|') if backslashes else name,
                                  contents)
        # ZipFile replaces backslashes on Windows, so add them afterwards
        raw = data.getvalue().replace(b'|', b'\\') if backslashes else data.getvalue()

        def fake_download(_url, file):
            file.write(raw)

        with mock.patch('netkan.mod_analyzer.download_stream_to_file', fake_download):
            return ModAnalyzer(ident, 'https://example.com/mod.zip',
                               mock.Mock(mod_root='GameData')).get_netkan_properties()

    def test_default_install(self):
        self.assertNotIn('install', self.analyze('TestMod', {
            'GameData/TestMod/TestMod.dll': '',
        }))

    def test_backslashes(self):
        props = self.analyze('TestMod', {
            'GameData/TestMod/TestMod.version': '{}',
            'GameData/TestMod/Parts/part.cfg':  'PART\n{\n}\n',
        }, backslashes=True)
        self.assertNotIn('install', props)
        self.assertEqual(props['tags'], ['parts'])
