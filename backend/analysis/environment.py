"""분석한 뒤에 프로젝트의 Python 버전이나 운영체제가 변경되었는지 확인한다. 저장하지 않는다."""

from .models import AnalysisRun


def is_environment_changed(run):
    """분석 당시와 지금의 팀 환경이 다른지. 환경을 기록하지 않은 분석은 알 수 없으므로 False."""
    project, before = run.project, run.environment
    if not before.get('python_version'):
        return False
    return (
        before['python_version'] != project.python_version
        or set(before.get('platforms', [])) != set(project.platforms))


def latest_run(files):
    """이 묶음의 파일을 모두, 그 파일만 분석한 가장 최근 기록. 없으면 None."""
    runs = AnalysisRun.objects.filter(
        dependency_file__in=files.ids, status__in=[AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL])
    return next((run for run in runs.select_related('project') if set(run.file_ids) == set(files.ids)), None)


def analysis_state(project, files):
    """지금 파일 묶음(FileSet)과 환경의 분석 상태 {status, run_id, analysed_environment, analysed_at}. 파일이 없으면 files는 None이다.

    status는 no_file, not_analysed, environment_changed(환경이 변경된 뒤 다시 분석하지 않음), up_to_date이다.
    """
    if files is None:
        return {'status': 'no_file', 'run_id': None, 'analysed_environment': None, 'analysed_at': None}
    run = latest_run(files)
    if run is None:
        return {'status': 'not_analysed', 'run_id': None, 'analysed_environment': None, 'analysed_at': None}
    return {
        'status': 'environment_changed' if is_environment_changed(run) else 'up_to_date',
        'run_id': run.pk, 'analysed_environment': run.environment, 'analysed_at': run.completed_at}
