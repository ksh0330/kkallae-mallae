from projects.importers import convert
from projects.tests_importers import ImporterTestCase, read

CONTENT = '''name: demo  # 이름
channels:
  - conda-forge
dependencies:
  - python=3.11
  - pip
  - conda-forge::numpy=1.26.4  # 행렬
  - pip:
      - "flask==3.0.0"
      - requests>=2.31  # 통신
      - -r extra.txt
      - tool @ https://example.com/tool.whl
  - scipy
prefix: /opt/conda
'''


class CondaTests(ImporterTestCase):
    def test_reads_only_pip_entries(self):
        lines, unread = read('environment.yml', CONTENT)
        self.assertEqual(lines, ['flask==3.0.0', 'requests>=2.31'])
        self.assertEqual(list(unread), [
            'python=3.11', 'pip', 'conda-forge::numpy=1.26.4', '-r extra.txt', 'tool @ https://example.com/tool.whl', 'scipy'])
        self.assertIn('conda', unread['scipy'])
        self.assertIn('다른 파일', unread['-r extra.txt'])
        entries = {entry['text']: entry for entry in convert('environment.yml', CONTENT).unread}
        self.assertEqual([entries[name]['is_package'] for name in ('python=3.11', 'pip', 'scipy')], [False, False, True])
        self.assertEqual(entries['scipy']['line_number'], 13)

    def test_list_without_indentation_and_other_names(self):
        for name in ['environment.yaml', 'env-dev.yml']:
            result = convert(name, 'dependencies:\n- numpy\n- pip:\n  - flask==3.0.0\n')
            self.assertEqual((result.label, result.lines), ('environment.yml', ['flask==3.0.0']))

    def test_unreadable(self):
        self.assertUnreadable('docker-compose.yml', 'services:\n  web:\n    image: x\n', 'invalid_format')
        self.assertUnreadable('environment.yml', 'dependencies: [python, {pip: [flask]}]\n', 'invalid_format')
        self.assertUnreadable('environment.yml', 'dependencies:\n  - numpy\n', 'no_requirements')

    def test_message_names_a_package_when_nothing_is_readable(self):
        with self.assertRaisesRegex(ValueError, 'numpy=1: conda로'):
            convert('environment.yml', 'dependencies:\n  - python=3.11\n  - numpy=1\n')
