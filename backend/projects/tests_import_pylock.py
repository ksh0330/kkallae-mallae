from projects.importers import convert
from projects.tests_importers import ImporterTestCase, read


class PylockTests(ImporterTestCase):
    def test_reads_what_is_installed_by_default(self):
        lines, unread = read('pylock.toml', '''
lock-version = "1.0"
extras = ["fast"]
dependency-groups = ["dev", "base"]
default-groups = ["base"]
[[packages]]
name = "web"
version = "1.0"
index = "https://pypi.org/simple/"
[[packages]]
name = "win"
version = "2.0"
marker = "sys_platform == 'win32'"
[[packages]]
name = "tester"
version = "3.0"
marker = "'dev' in dependency_groups"
[[packages]]
name = "speed"
version = "3.1"
marker = "'fast' in extras and sys_platform == 'win32'"
[[packages]]
name = "always"
version = "4.0"
marker = "'base' in dependency_groups"
[[packages]]
name = "gitted"
[packages.vcs]
type = "git"
url = "https://github.com/o/r"
[[packages]]
name = "torch"
version = "5.0"
index = "https://download.pytorch.org/whl/cu118"
[[packages]]
name = "noversion"
''')
        self.assertEqual(lines, ['web==1.0', 'win==2.0 ; sys_platform == "win32"', 'always==4.0'])
        self.assertEqual(list(unread), ['gitted', 'torch 5.0', 'noversion', 'packages: tester, speed'])

    def test_named_lock_files(self):
        content = '[[packages]]\nname = "web"\nversion = "1.0"\n'
        for name in ['pylock.toml', 'pylock.deploy.toml']:
            self.assertEqual(convert(name, content).label, 'pylock.toml')

    def test_unreadable(self):
        self.assertUnreadable('pylock.toml', 'packages = [', 'invalid_format')
        for content in ['packages = 1', 'packages = [1]', '[[packages]]\nname = 1\n']:
            self.assertUnreadable('pylock.toml', content, 'no_requirements')
