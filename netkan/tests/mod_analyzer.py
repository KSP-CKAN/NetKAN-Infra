# pylint: disable-all
# flake8: noqa

import io
from unittest import TestCase, mock
from zipfile import ZipFile

from netkan.mod_analyzer import ModAnalyzer


class TestModAnalyzer(TestCase):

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

    def test_unique_folder(self):
        self.assertEqual(self.analyze('TestMod', {
            'README.md':                 '',
            'GameData/Other/Other.dll':  '',
        })['install'], [{'find': 'Other', 'install_to': 'GameData'}])

    def test_gamedata_inside_folder_with_same_name(self):
        for files in (['TestMod/GameData/TestMod/TestMod.dll'],
                      ['TestMod/README.md', 'GameData/TestMod/TestMod.dll']):
            with self.subTest(files=files):
                self.assertEqual(
                    self.analyze('TestMod', {name: '' for name in files})['install'],
                    [{'find': 'GameData/TestMod', 'install_to': 'GameData'}])

    def test_gamedata_inside_other_folder(self):
        self.assertNotIn('install', self.analyze('TestMod', {
            'TestMod-1.0/GameData/TestMod/TestMod.dll': '',
        }))

    def test_same_name_deeper_in_mod(self):
        self.assertNotIn('install', self.analyze('TestMod', {
            'GameData/TestMod/TestMod/TestMod.dll': '',
        }))

    def test_multiple_folders(self):
        files = {'GameData/One/One.dll': '', 'GameData/Two/Two.dll': ''}
        self.assertEqual(self.analyze('TestMod', files)['install'][0]['find'], '')
        self.assertEqual(self.analyze('One', files)['install'][0]['find'], 'GameData/One')
