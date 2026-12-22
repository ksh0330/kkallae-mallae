"""STEP 6. 취약점 관련 버전의 상세 메타데이터 수집 -> raw/pypi/versions/

대상: 모든 수정 버전 + 수정 직전/최고 영향 버전(대표). 그 외 영향 버전의 존재 여부, 릴리스 날짜,
Python 지원 버전, Yanked 정보는 프로젝트 응답의 releases로 이미 확보되어 추가 호출하지 않는다.

사용: python data/scripts/collect_fixed_versions.py [--dry-run] [--refresh]
"""
import argparse

from common import (Client, FetchError, now, progress, pypi_raw, pypi_url, read_raw, record_errors, record_run)
from osv_records import (Releases, load_records, pypi_affected, representative_affected, verified_targets,
                         version_events)


def plan():
    names = verified_targets()
    releases, latest = {}, {}
    for name in names:
        body = read_raw(pypi_raw(name))["body"]
        releases[name], latest[name] = Releases(body), body["info"]["version"]
    wanted, fixed_count = {}, set()
    for record, _, _ in load_records(names).values():
        if record.get("withdrawn"):
            continue
        for _, name, item in pypi_affected(record):
            if name not in releases:
                continue
            for version in version_events(item, "fixed"):
                fixed_count.add((name, version))
                # 릴리스 목록에 없으면 원문 버전으로 직접 조회해 404인지 확인한다.
                wanted[(name, releases[name].match(version) or version)] = None
            for version in representative_affected(item, releases[name]):
                wanted[(name, version)] = None
    # 최신 버전은 STEP 4 응답에 상세가 포함되어 있다.
    return sorted(k for k in wanted if k[1] != latest[k[0]]), len(fixed_count)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    started, client = now(), Client()
    wanted, fixed = plan()
    cached = sum(pypi_raw(n, v).exists() for n, v in wanted)
    print(f"수정 버전 {fixed}종, 상세 조회 대상 {len(wanted)}건(캐시 {cached}건)", flush=True)
    if args.dry_run:
        return
    errors, ok, missing = [], 0, 0
    for i, (name, version) in enumerate(wanted, 1):
        try:
            envelope = client.cached(pypi_raw(name, version), pypi_url(name, version), args.refresh)
            ok += envelope["status"] == 200
            missing += envelope["status"] == 404
        except FetchError as exc:
            errors.append({"package": name, "version": version, "url": exc.url, "reason": exc.reason,
                           "status": exc.status, "at": now()})
        progress("버전 상세", i, len(wanted), ok, len(errors), every=200)
    record_errors("pypi_versions", errors)
    record_run("pypi_versions", started, http_requests=client.requests, requested=len(wanted), ok=ok,
               not_found_on_pypi=missing, failed=len(errors))
    print(f"성공 {ok}, PyPI에 없음 {missing}, 실패 {len(errors)}")


if __name__ == "__main__":
    main()
