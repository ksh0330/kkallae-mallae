"""분석한 뒤에 프로젝트의 Python 버전이나 운영체제가 바뀌었는지 확인한다. 저장하지 않는다."""

from .models import AnalysisRun


def is_environment_changed(run):
    """분석 당시와 지금의 팀 환경이 다른지. 환경을 기록하지 않은 분석은 알 수 없으므로 False."""
    project, before = run.project, run.environment
    if not before.get('python_version'):
        return False
    return (
        before['python_version'] != project.python_version
        or set(before.get('platforms', [])) != set(project.platforms))


def analysis_state(project, dependency_file):
    """지금 파일과 환경의 분석 상태 {status, run_id, analysed_environment}.

    status는 no_file, not_analysed, environment_changed(환경이 바뀐 뒤 다시 분석하지 않음), up_to_date이다.
    """
    if dependency_file is None:
        return {'status': 'no_file', 'run_id': None, 'analysed_environment': None}
    run = project.analysis_runs.filter(
        dependency_file=dependency_file,
        status__in=[AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL]).first()
    if run is None:
        return {'status': 'not_analysed', 'run_id': None, 'analysed_environment': None}
    return {
        'status': 'environment_changed' if is_environment_changed(run) else 'up_to_date',
        'run_id': run.pk, 'analysed_environment': run.environment}
