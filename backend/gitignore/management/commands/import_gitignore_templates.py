"""github/gitignore(CC0-1.0)를 받아 둔 폴더에서 템플릿을 읽어 data/templates.json을 다시 만든다.

git clone https://github.com/github/gitignore.git <폴더>
python manage.py import_gitignore_templates <폴더>
"""

import json
import re
import subprocess
from pathlib import PurePosixPath

from django.core.management.base import BaseCommand, CommandError

from gitignore.library import DATA_FILE

SOURCE = 'https://github.com/github/gitignore'
LICENSE = 'CC0-1.0'
SYMLINK = '120000'


def make_key(name):
    return re.sub(r'[^a-z0-9]', '', name.lower().replace('+', 'p'))


class Command(BaseCommand):
    help = 'github/gitignore 저장소에서 템플릿을 읽어 저장한다.'

    def add_arguments(self, parser):
        parser.add_argument('folder')

    def handle(self, *args, folder, **options):
        # 작업 폴더의 파일은 Windows에서 줄바꿈이 바뀔 수 있어 커밋된 내용을 읽는다.
        def git(*command):
            result = subprocess.run(['git', '-C', folder, *command], capture_output=True)
            if result.returncode:
                raise CommandError(result.stderr.decode('utf-8', 'replace'))
            return result.stdout.decode('utf-8')

        if 'CC0 1.0 Universal' not in git('show', 'HEAD:LICENSE'):
            raise CommandError('라이선스가 CC0-1.0이 아닙니다. 내용을 확인하세요.')

        templates = {}
        for entry in git('ls-tree', '-r', '-z', 'HEAD').split('\0'):
            if not entry:
                continue
            info, path = entry.split('\t')
            path = PurePosixPath(path)
            # community 폴더에는 다른 템플릿에 더해 써야 하는 것이 섞여 있어 넣지 않는다.
            if path.suffix != '.gitignore' or str(path.parent) not in ('.', 'Global') or not path.stem:
                continue
            content = git('show', f'HEAD:{path}')
            if info.split()[0] == SYMLINK:
                content = git('show', f'HEAD:{path.parent / content.strip()}')
            key = make_key(path.stem)
            if key in templates:
                raise CommandError(f'키가 겹칩니다: {key}')
            templates[key] = {'name': path.stem, 'content': content.strip('\n')}

        data = {
            'source': SOURCE, 'license': LICENSE, 'commit': git('rev-parse', 'HEAD').strip(),
            'templates': dict(sorted(templates.items())),
        }
        with open(DATA_FILE, 'w', encoding='utf-8', newline='\n') as file:
            json.dump(data, file, ensure_ascii=False, indent=1)
            file.write('\n')
        self.stdout.write(f'템플릿 {len(templates)}개를 저장했습니다.')
