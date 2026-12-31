# pylint: disable-all
# flake8: noqa

import io
from unittest import TestCase, mock
from zipfile import ZipFile

from netkan.mod_analyzer import ModAnalyzer


class TestModAnalyzer(TestCase):

    CRAFT = 'ship = Test\ntype = VAB\n'

    @staticmethod
    def analyze(ident, files):
        data = io.BytesIO()
        with ZipFile(data, 'w') as zip_file:
            for name, contents in files.items():
                zip_file.writestr(name, contents)

        def fake_download(_url, file):
            file.write(data.getvalue())

        with mock.patch('netkan.mod_analyzer.download_stream_to_file', fake_download):
            return ModAnalyzer(ident, 'https://example.com/mod.zip',
                               mock.Mock(mod_root='GameData')).get_netkan_properties()

    def test_default_install(self):
        self.assertNotIn('install', self.analyze('TestMod', {
            'GameData/TestMod/TestMod.dll': '',
        }))

    def test_crafts_in_versioned_folder(self):
        self.assertEqual(self.analyze('TestMod', {
            'TestMod-1.0/GameData/TestMod/TestMod.dll': '',
            'TestMod-1.0/Ships/VAB/One.craft':          self.CRAFT,
            'TestMod-1.0/Ships/VAB/Two.craft':          self.CRAFT,
        })['install'], [
            {'find': 'TestMod',   'install_to': 'GameData', 'filter_regexp': r'\.craft$'},
            {'find': 'Ships/VAB', 'install_to': 'Ships'},
        ])

    def test_crafts_elsewhere(self):
        for path in ('Ships/VAB/One.craft', 'Crafts/One.craft', 'TestMod-1.0/Ships/SPH/One.craft'):
            with self.subTest(path=path):
                self.assertEqual(self.analyze('TestMod', {
                    'GameData/TestMod/TestMod.dll': '',
                    path:                           self.CRAFT,
                })['install'][1:], [{'file': path, 'install_to': 'Ships/VAB'}])
