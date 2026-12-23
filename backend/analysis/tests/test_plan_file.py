from django.test import SimpleTestCase

from projects.models import DependencyFile

from ..plan_file import plan_files


def plan(*changes, statuses=('resolved',), strategy='keep_major'):
    return {'strategy': strategy, 'status': 'unknown', 'environments': [{'status': status} for status in statuses],
            'changes': [{'from': '1.0', 'to': '2.0', 'direct': True, **change} for change in changes]}


class PlanFileTests(SimpleTestCase):
    def files(self, content, *plans):
        results = plan_files([DependencyFile(raw_content=content)], list(plans))
        for result in results:
            [file] = result.pop('files')
            self.assertEqual(file['requirements_txt'], result['requirements_txt'])
        return results

    def test_direct_changes_are_applied_and_other_lines_kept(self):
        content = '# memo\nWeb[x]==1.0 ; python_version > "3"  # why\nother==1.0\nopen>=1\n'
        self.assertEqual(self.files(content, plan(
            {'package': 'web'}, {'package': 'open'}, {'package': 'hidden', 'direct': False},
        )), [{'strategy': 'keep_major', 'skipped': [], 'requirements_txt':
              '# memo\nWeb[x]==2.0 ; python_version > "3"  # why\nother==1.0\nopen==2.0\n'}])

    def test_changes_that_depend_on_the_environment_are_left_to_the_user(self):
        [result] = self.files('web==1.0\ntwo==1.0 ; os_name == "nt"\ntwo==1.1 ; os_name != "nt"\n', plan(
            {'package': 'web', 'environments': [{'platform': 'macos'}]}, {'package': 'two'}))
        self.assertEqual(result['skipped'], ['two', 'web'])
        self.assertIn('web==1.0\n', result['requirements_txt'])
        self.assertIn('two==1.1', result['requirements_txt'])

    def test_no_file_without_a_combination(self):
        self.assertEqual(self.files('web==1.0', plan({'package': 'web'}, statuses=['resolved', 'conflict'])), [])
        self.assertEqual(self.files('web==1.0', plan({'package': 'web'}, statuses=[])), [])
        self.assertEqual(self.files('web==1.0\n' * 101, plan({'package': 'web'})), [])
