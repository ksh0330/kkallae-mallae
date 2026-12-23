import json

from projects.tests_importers import ImporterTestCase, read

PYPI = {'name': 'pypi', 'url': 'https://pypi.org/simple', 'verify_ssl': True}


class PipfileLockTests(ImporterTestCase):
    def lock(self, default, sources=(PYPI,), **groups):
        return read('Pipfile.lock', json.dumps({'_meta': {'sources': list(sources)}, 'default': default, **groups}))

    def test_reads_the_default_group(self):
        lines, unread = self.lock({
            'web': {'hashes': ['sha256:aa'], 'index': 'pypi', 'version': '==1.0', 'extras': ['x']},
            'win': {'version': '==2.0', 'markers': "sys_platform == 'win32'"},
            'open': {'version': '*'},
            'gitted': {'git': 'https://github.com/o/r', 'ref': 'abc'},
            'odd': 'x',
        }, develop={'tester': {'version': '==1'}})
        self.assertEqual(lines, ['web==1.0', 'win==2.0 ; sys_platform == "win32"', 'open'])
        self.assertEqual(list(unread), ['gitted', 'odd', 'groups: develop'])

    def test_other_indexes_are_not_looked_up(self):
        private = {'name': 'private', 'url': 'https://pypi.example.com/simple'}
        lines, unread = self.lock(
            {'a': {'version': '==1'}, 'b': {'version': '==1', 'index': 'pypi'}}, sources=[private, PYPI])
        self.assertEqual((lines, list(unread)), (['b==1'], ['a ==1']))

    def test_unreadable(self):
        self.assertUnreadable('Pipfile.lock', '{', 'invalid_format')
        self.assertUnreadable('Pipfile.lock', '[' * 90000, 'invalid_format')
        for content in ['[]', '1', '{}', '{"default": []}', '{"_meta": 1, "default": {}}']:
            with self.subTest(content=content):
                self.assertUnreadable('Pipfile.lock', content, 'no_requirements')
