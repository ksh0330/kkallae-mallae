"""버전을 `==`로 고정하지 않은 줄을, 지금 설치하면 받는 버전으로 확인한다.

파일에 적힌 버전이 아니라 조합 계산(uv)이 고른 버전이므로 항목의 상태(AnalysisItem)는 바꾸지 않고 따로 담는다.
나중에 설치하면 다른 버전이 받아질 수 있다.
"""

from .lookup import NO_KNOWN
from .requirements_parser import VERSION_NOT_PINNED
from .resolver import requirement_text, solve_all, usable_lines

AFFECTED = 'affected'
UNKNOWN = 'unknown'


def check_unpinned(lines, environments, source, deadline):
    """[{line_number, package, specifier, version, security_status, evidence_ids}]

    환경마다 버전이 다르면 버전별로 하나씩 담는다. 버전을 정하지 못했으면 version은 빈 문자열이고 unknown이다.
    """
    targets = [line for line in lines if line.input_status == VERSION_NOT_PINNED]
    if not targets:
        return []
    solutions = solve_all(
        [requirement_text(line) for line in usable_lines(lines)], environments, deadline=deadline)
    advisories = source.advisories(sorted({line.normalized_name for line in targets}))

    results = []
    for line in targets:
        name = line.normalized_name
        # 환경 조건(marker) 때문에 설치하지 않는 환경에는 버전이 없다.
        versions = dict.fromkeys(solution.pins[name] for solution in solutions if name in solution.pins)
        for version in versions or ['']:
            affected, unclear = advisories[name].judge(version) if version else ([], [])
            if affected:
                status = AFFECTED
            elif not version or unclear or not advisories[name].complete:
                status = UNKNOWN
            else:
                status = NO_KNOWN
            results.append({
                'line_number': line.line_number, 'package': name, 'specifier': line.specifier,
                'version': version, 'security_status': status, 'evidence_ids': sorted(affected),
                # 비교(comparison.py)에서 쓴다. 조회가 일부라도 빠졌으면 해결됐다고 단정하지 않는다.
                'complete': bool(version) and not unclear and advisories[name].complete,
                'aliases': {
                    osv_id: record.aliases for osv_id in affected
                    if (record := advisories[name].records[osv_id]) is not None
                },
            })
    return results
