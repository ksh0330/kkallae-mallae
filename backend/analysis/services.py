"""분석 실행과 추가 요청 판정. 함수와 반환 형식은 docs/team-plan.md 5절의 계약이다.

아직 조합 계산과 외부 조회를 연결하지 않은 예시 버전이다. plans와 판정 JSON은 고정된 예시 값이고
실제 판정이 아니다. 내부 구현만 바꾸고 형식은 유지한다.
"""

from django.db import transaction
from django.utils import timezone

from packages.models import Package
from vulnerabilities.judgement import JUDGEMENT_VERSION

from .models import AnalysisItem, AnalysisRun
from .requirements_parser import RequirementsFileError, parse_requirements


def _check_file(project, dependency_file):
    if dependency_file is not None and dependency_file.project_id != project.pk:
        raise ValueError('다른 프로젝트의 의존성 파일입니다.')


def _environments(project):
    return [
        {'python_version': project.python_version, 'platform': platform, 'status': 'resolved'}
        for platform in project.platforms
    ]


def _example_plans(project):
    return [
        {
            'strategy': 'keep_major',
            'status': 'resolved',
            'changes': [{
                'package': 'djangorestframework', 'from': '3.16.1', 'to': '3.18.3',
                'direct': True, 'major': False,
            }],
            'remaining': [],
            'environments': _environments(project),
        },
        {
            'strategy': 'resolve_all', 'status': 'resolved', 'changes': [], 'remaining': [],
            'environments': _environments(project),
        },
    ]


def run_analysis(project, dependency_file):
    """AnalysisRun을 만들어 반환한다. 분석할 수 없는 파일이면 status가 failed이다.

    예시 버전: 줄 해석 결과는 실제 값이지만 취약점을 조회하지 않으므로 항목은 모두 미평가이고
    status는 partial이다.
    """
    _check_file(project, dependency_file)
    run = AnalysisRun(
        project=project, dependency_file=dependency_file, snapshot_content=dependency_file.raw_content,
        environment={'python_version': project.python_version, 'platforms': project.platforms},
        judgement_version=JUDGEMENT_VERSION,
        previous_run=AnalysisRun.objects.filter(
            project=project, status__in=[AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL],
        ).first(),
    )
    try:
        lines = parse_requirements(dependency_file.raw_content)
    except RequirementsFileError as exc:
        lines, run.status, run.error_code = [], AnalysisRun.Status.FAILED, exc.code
    else:
        run.status, run.plans = AnalysisRun.Status.PARTIAL, _example_plans(project)

    packages = dict(Package.objects.filter(
        normalized_name__in={line.normalized_name for line in lines},
    ).values_list('normalized_name', 'pk'))
    run.completed_at = timezone.now()
    with transaction.atomic():
        run.save()
        AnalysisItem.objects.bulk_create([
            AnalysisItem(
                analysis_run=run, line_number=line.line_number, raw_line=line.raw_line,
                package_name=line.package_name, normalized_name=line.normalized_name,
                package_id=packages.get(line.normalized_name), specifier=line.specifier,
                environment_marker=line.environment_marker, pinned_version=line.pinned_version,
                input_status=line.input_status,
            ) for line in lines
        ])
    return run


def evaluate_request(project, dependency_file, requirement):
    """패키지 추가 요청의 판정 JSON(dict). DB에 저장하지 않는다.

    dependency_file은 프로젝트에 아직 파일이 없으면 None이다.
    예시 버전: requirement와 관계없이 항상 같은 review 판정을 돌려준다.
    """
    _check_file(project, dependency_file)
    return {
        'schema_version': 1,
        'requirement': requirement,
        'verdict': 'review',
        'reasons': [{
            'code': 'VULNERABLE', 'package': 'ecdsa', 'message': '수정 버전이 없는 취약점이 있습니다.',
            'evidence_ids': ['GHSA-wj6h-64fc-37mp'],
        }],
        'environments': _environments(project),
        'alternatives': [{'package': 'pyjwt', 'score': 0.44}],
        'checked_at': timezone.localtime().isoformat(timespec='seconds'),
    }
