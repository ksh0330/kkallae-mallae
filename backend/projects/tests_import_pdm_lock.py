from projects.tests_importers import ImporterTestCase, read

PACKAGE = '[[package]]\nname = "{}"\nversion = "1.0"\n{}\n'


class PdmLockTests(ImporterTestCase):
    def test_reads_the_default_group(self):
        lines, unread = read('pdm.lock', ''.join([
            PACKAGE.format('web', 'groups = ["default", "test"]'),
            # extras를 고른 패키지는 같은 이름으로 한 번 더 적혀 있다.
            PACKAGE.format('web', 'groups = ["default"]\nextras = ["fast"]'),
            PACKAGE.format('win', 'groups = ["default"]\nmarker = "sys_platform == \\"win32\\""'),
            PACKAGE.format('gitted', 'groups = ["default"]\ngit = "https://github.com/o/r"'),
            PACKAGE.format('tester', 'groups = ["test"]'),
        ]))
        self.assertEqual(lines, ['web==1.0', 'win==1.0 ; sys_platform == "win32"'])
        self.assertEqual(list(unread), ['gitted 1.0', 'groups: test'])

    def test_lock_without_groups_reads_everything_and_says_so(self):
        lines, unread = read('pdm.lock', PACKAGE.format('web', '') + PACKAGE.format('tester', ''))
        self.assertEqual((lines, list(unread)), (['web==1.0', 'tester==1.0'], ['groups']))

    def test_unreadable(self):
        self.assertUnreadable('pdm.lock', '[[package]', 'invalid_format')
        self.assertUnreadable('pdm.lock', 'package = [1]', 'no_requirements')
