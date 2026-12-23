"""원본에서 대상 패키지의 OSV 레코드를 읽고 버전 이벤트를 해석하는 공용 함수."""
import json
import zipfile

from packaging.version import InvalidVersion, Version

from common import OSV_DUMP, OSV_DUMP_URL, PROCESSED, RAW, norm, pypi_raw, read_json, read_raw

QUERIES = RAW / "osv" / "queries.json.gz"


def parse(version):
    try:
        return Version(version)
    except InvalidVersion:
        return None


def verified_targets():
    """PyPI 조회에 성공한 대상 패키지 이름 목록."""
    names = [t["normalized_name"] for t in read_json(PROCESSED / "package_targets.json")]
    return [n for n in names if pypi_raw(n).exists() and read_raw(pypi_raw(n))["status"] == 200]


def pypi_affected(record):
    """(affected 배열 내 위치, 정규화 패키지명, affected 항목). PyPI 생태계만."""
    for index, item in enumerate(record.get("affected", [])):
        package = item.get("package") or {}
        if package.get("ecosystem") == "PyPI":
            yield index, norm(package["name"]), item


def load_records(targets):
    """{OSV ID: (record, 출처 URL, 수집 시점)}. 덤프 + API 보완분(더 최신이면 우선)."""
    targets = set(targets)
    dump_at = read_json(OSV_DUMP.with_name(OSV_DUMP.name + ".meta.json"))["fetched_at"]
    records = {}
    with zipfile.ZipFile(OSV_DUMP) as archive:
        for entry in archive.namelist():
            record = json.loads(archive.read(entry))
            if any(name in targets for _, name, _ in pypi_affected(record)):
                records[record["id"]] = (record, OSV_DUMP_URL, dump_at)
    for path in sorted((RAW / "osv" / "vulns").glob("*.json.gz")):
        envelope = read_raw(path)
        record = envelope["body"]
        previous = records.get(record["id"])
        if previous and (previous[0].get("modified") or "")[:19] > (record.get("modified") or "")[:19]:
            continue
        if any(name in targets for _, name, _ in pypi_affected(record)):
            records[record["id"]] = (record, envelope["url"], envelope["fetched_at"])
    return records


def version_events(item, kind):
    """버전 범위(ECOSYSTEM/SEMVER)의 이벤트 값. GIT 범위의 값은 커밋이므로 제외한다."""
    values = []
    for span in item.get("ranges", []):
        if span.get("type") in ("ECOSYSTEM", "SEMVER"):
            values += [e[kind] for e in span.get("events", []) if kind in e]
    return list(dict.fromkeys(values))


class Releases:
    """PyPI 프로젝트 응답의 릴리스 목록에서 원문 또는 PEP 440 동등 버전을 찾는다."""

    def __init__(self, body):
        self.files = body.get("releases") or {}
        self.by_parsed = {}
        for raw in self.files:
            parsed = parse(raw)
            # 표기만 다른 동등 버전이 함께 등록된 경우 배포 파일이 있는 쪽을 우선한다.
            if parsed is not None and (parsed not in self.by_parsed
                                       or (self.files[raw] and not self.files[self.by_parsed[parsed]])):
                self.by_parsed[parsed] = raw

    def match(self, version):
        if version in self.files:
            return version
        parsed = parse(version)
        return self.by_parsed.get(parsed) if parsed is not None else None


def representative_affected(item, releases):
    """영향받는 버전 중 상세 조회할 대표값: 각 fixed 직전 및 전체에서 가장 높은 영향 버전."""
    listed = sorted({(parse(m), m) for m in map(releases.match, item.get("versions", [])) if m and parse(m)})
    if not listed:
        return []
    chosen = {listed[-1][1]}
    for fixed in version_events(item, "fixed"):
        limit = parse(fixed)
        below = [raw for parsed, raw in listed if limit is not None and parsed < limit]
        if below:
            chosen.add(below[-1])
    return sorted(chosen)
