"""OSV affected 객체로 특정 버전의 영향 여부를 판정한다.

OSV 스키마의 Evaluation 알고리즘을 따른다: https://ossf.github.io/osv-schema/#evaluation
근거를 평가하지 못하면 '영향 없음'이 아니라 unknown으로 남긴다.
철회(withdrawn)된 레코드는 호출하는 쪽에서 제외한다.
"""

from dataclasses import dataclass, field

from packages.versions import parse_version

# 판정 결과가 달라지는 변경을 하면 올린다. 분석 이력에 함께 저장한다.
JUDGEMENT_VERSION = '1'

AFFECTED = 'affected'
NOT_AFFECTED = 'not_affected'
UNKNOWN = 'unknown'

UNPARSEABLE = 'unparseable_version'
UNSUPPORTED_RANGE = 'unsupported_range'
NO_VERSION_EVIDENCE = 'no_version_evidence'


@dataclass(frozen=True)
class Judgement:
    status: str
    matched_by: list = field(default_factory=list)
    unevaluated: list = field(default_factory=list)


def _in_range(version, events):
    """True/False. 이벤트를 해석할 수 없으면 None."""
    timeline, limits = [], []
    for event in events:
        for kind in ('introduced', 'fixed', 'last_affected', 'limit'):
            if kind not in event:
                continue
            raw = event[kind]
            if kind == 'limit' and raw == '*':  # 무한대
                return _in_range(version, [e for e in events if 'limit' not in e])
            if kind == 'introduced' and raw == '0':  # 모든 버전보다 앞선 특수값
                timeline.append(((0,), kind, None))
                continue
            bound = parse_version(raw)
            if bound is None:
                return None
            if kind == 'limit':
                limits.append(bound)
            else:
                timeline.append(((1, bound), kind, bound))
    if not any(kind == 'introduced' for _, kind, _ in timeline):
        return None  # 스키마상 introduced가 필수이므로 근거로 쓸 수 없다
    if limits and not any(version < limit for limit in limits):
        return False

    vulnerable = False
    # 원본 이벤트가 버전순이 아닌 경우가 있어 정렬한다(안정 정렬).
    for _, kind, bound in sorted(timeline, key=lambda item: item[0]):
        if kind == 'introduced':
            if bound is None or version >= bound:
                vulnerable = True
        elif kind == 'fixed':
            if version >= bound:
                vulnerable = False
        elif version > bound:
            vulnerable = False
    return vulnerable


def judge(affected, raw_version):
    """같은 패키지의 affected 객체 목록 전체에 대해 raw_version을 판정한다."""
    version = parse_version(raw_version)
    matched, unevaluated = [], []

    for index, item in enumerate(affected):
        versions = item.get('versions') or []
        ranges = item.get('ranges') or []
        has_evidence = bool(versions)

        if raw_version in versions or (
            version is not None and any(parse_version(listed) == version for listed in versions)
        ):
            matched.append(f'affected[{index}].versions')

        for position, span in enumerate(ranges):
            kind = span.get('type')
            if kind == 'GIT':
                continue  # 커밋 범위. 아래에서 유일한 근거일 때만 미평가로 남긴다
            has_evidence = True
            if kind != 'ECOSYSTEM':
                unevaluated.append(UNSUPPORTED_RANGE)
                continue
            result = _in_range(version, span.get('events') or []) if version is not None else None
            if result is None:
                unevaluated.append(UNPARSEABLE)
            elif result:
                matched.append(f'affected[{index}].ranges[{position}]')

        if version is None and versions and not ranges:
            unevaluated.append(UNPARSEABLE)
        if not has_evidence:
            unevaluated.append(NO_VERSION_EVIDENCE)

    if matched:
        status = AFFECTED
    elif unevaluated or not affected:
        status = UNKNOWN
    else:
        status = NOT_AFFECTED
    return Judgement(status, matched, sorted(set(unevaluated)))


def fixed_versions(affected):
    """fixed 이벤트 값. last_affected, limit, GIT 커밋은 수정 버전이 아니므로 제외한다."""
    values = []
    for item in affected:
        for span in item.get('ranges') or []:
            if span.get('type') in ('ECOSYSTEM', 'SEMVER'):
                values += [event['fixed'] for event in span.get('events') or [] if 'fixed' in event]
    return list(dict.fromkeys(values))
