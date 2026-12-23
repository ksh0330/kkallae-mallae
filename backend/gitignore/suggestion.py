"""프로젝트에 저장된 운영체제, Python 버전, 패키지로 알맞은 항목을 고른다. AI를 쓰지 않는다."""

from analysis.requirements_parser import RequirementsFileError, parse_requirements

from .env_example import PACKAGES as ENV_PACKAGES
from .library import library

# 패키지를 쓰면 생기는 파일이 Python 규칙에 없는 경우만 적는다.
PACKAGES = {
    'django': ('django', 'djangorestframework'),
    'ansible': ('ansible', 'ansible-core'),
    'langchain': ('langgraph', 'langgraph-cli', 'langgraph-api'),
    'scons': ('scons',),
    'platformio': ('platformio',),
}


def _package_names(project):
    """최신 의존성 파일의 {정규화한 이름: 적힌 이름}."""
    latest = project.dependency_files.first()
    if latest is None:
        return {}
    try:
        lines = parse_requirements(latest.raw_content)
    except RequirementsFileError:
        return {}
    return {line.normalized_name: line.package_name for line in lines if line.normalized_name}


def suggest(project):
    """(고른 항목과 이유, .env.example에 이름을 넣을 패키지)."""
    reasons = {key: '팀이 쓰는 운영체제' for key in project.platforms}
    reasons['python'] = f'프로젝트 버전 {project.python_version}'
    names = _package_names(project)
    for key, packages in PACKAGES.items():
        found = next((names[name] for name in packages if name in names), None)
        if found:
            reasons[key] = f'등록한 패키지 {found}'
    reasons['agents'] = '개인 설정과 대화 기록'
    templates = [
        {'key': key, 'name': item['name'], 'reason': reasons[key]}
        for key, item in library().items() if key in reasons
    ]
    return templates, [name for name in ENV_PACKAGES if name in names]
