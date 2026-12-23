"""lock 파일의 의존 관계를 따라가며 패키지마다 설치되는 조건(marker)을 구한다."""

from analysis.requirements_parser import MAX_TEXT

from .common import UnreadableFile

ALWAYS = frozenset()
MAX_STEPS = 50_000
MAX_CONDITIONS = 8  # 한 경로에서 모으는 조건의 수. 넘는 조건은 버려 더 넓은 조건이 된다
MAX_WAYS = 8  # 서로 다른 조건의 수. 넘으면 모든 경로에 공통인 조건만 남긴다


def _simplify(ways):
    """조건 묶음의 집합에서 더 넓은 조건에 포함되는 것을 뺀다."""
    kept = {way for way in ways if not any(other < way for other in ways)}
    return kept if len(kept) <= MAX_WAYS else {frozenset.intersection(*kept)}


def _wrap(marker, alone):
    return f'({marker})' if ' or ' in marker and not alone else marker


def _text(ways):
    if ALWAYS in ways:
        return ''
    return ' or '.join(sorted(
        ' and '.join(_wrap(marker, len(way) == 1) for marker in sorted(way)) for way in ways))


def install_markers(roots, dependencies_of):
    """{항목: marker}. dependencies_of(항목)은 [(다음 항목, marker)]를 돌려준다. 순환이 있어도 끝난다."""
    found = {root: {ALWAYS} for root in roots}
    waiting, steps = list(found), 0
    while waiting:
        current = waiting.pop()
        for following, marker in dependencies_of(current):
            steps += 1
            if steps > MAX_STEPS:
                raise UnreadableFile('too_complex', '의존 관계가 너무 복잡해 읽을 수 없습니다.')
            extra = frozenset([marker]) if marker else ALWAYS
            before = found.get(following, set())
            after = _simplify(before | {
                way | extra if len(way) < MAX_CONDITIONS else way for way in found[current]})
            if after != before:
                found[following] = after
                waiting.append(following)
    return {item: marker_text(ways) for item, ways in found.items()}


def marker_text(ways):
    """너무 길면 모든 경로에 공통인 조건으로 줄인다. 조건이 넓어질 뿐 빠지는 환경은 없다."""
    text = _text(ways)
    if len(text) > MAX_TEXT:
        text = _text({frozenset.intersection(*ways)})
    return text if len(text) <= MAX_TEXT else ''
