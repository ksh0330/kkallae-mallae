from projects.tests_importers import ImporterTestCase, read


class PoetryLockTests(ImporterTestCase):
    def test_reads_the_main_group(self):
        lines, unread = read('poetry.lock', '''
[[package]]
name = "web"
version = "1.0"
optional = false
groups = ["main", "dev"]
[[package]]
name = "win"
version = "2.0"
optional = false
groups = ["main", "test"]
markers = {main = "os_name == \\"nt\\"", test = "sys_platform == \\"win32\\""}
[[package]]
name = "old"
version = "3.0"
optional = false
groups = ["main"]
markers = "python_version < \\"3.12\\""
[[package]]
name = "tester"
version = "4.0"
optional = false
groups = ["dev"]
[[package]]
name = "extra"
version = "5.0"
optional = true
groups = ["main"]
[[package]]
name = "gitted"
version = "6.0"
optional = false
groups = ["main"]
[package.source]
type = "git"
url = "https://github.com/o/r"
[[package]]
name = "torch"
version = "7.0"
optional = false
groups = ["main"]
[package.source]
type = "legacy"
url = "https://download.pytorch.org/whl/cu118"
[metadata]
lock-version = "2.1"
''')
        self.assertEqual(lines, ['web==1.0', 'win==2.0 ; os_name == "nt"', 'old==3.0 ; python_version < "3.12"'])
        self.assertEqual(list(unread), ['gitted 6.0', 'torch 7.0', 'groups: dev', 'optional: extra'])
        self.assertIn('저장소', unread['torch 7.0'])

    def test_older_lock_uses_the_conditions_of_dependencies(self):
        lines, unread = read('poetry.lock', '''
[[package]]
name = "click"
version = "8.0"
optional = false
[package.dependencies]
Colorama = {version = "*", markers = "platform_system == \\"Windows\\""}
[[package]]
name = "colorama"
version = "0.4"
optional = false
''')
        self.assertEqual(lines, ['click==8.0', 'colorama==0.4 ; platform_system == "Windows"'])
        self.assertIn('개발용', unread['groups'])

    def test_oldest_lock_separates_development_packages(self):
        package = '[[package]]\nname = "{0}"\nversion = "1"\ncategory = "{1}"\noptional = false\n'
        lines, unread = read('poetry.lock', package.format('web', 'main') + package.format('tester', 'dev'))
        self.assertEqual((lines, list(unread)), (['web==1'], ['groups: dev']))

    def test_unreadable(self):
        self.assertUnreadable('poetry.lock', '[[package]', 'invalid_format')
        self.assertUnreadable('poetry.lock', '[[package]]\nname = 1\n', 'no_requirements')
