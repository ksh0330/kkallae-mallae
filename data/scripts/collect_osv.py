"""STEP 5. OSV 취약점 수집 -> raw/osv/

1) querybatch로 패키지별 현재 취약점 ID 목록과 조회 상태를 확보한다(조회 상태의 근거).
2) 상세 레코드는 공개 덤프(PyPI/all.zip)를 우선 사용하고, 덤프에 없거나
   수정 시각이 다른 ID만 /v1/vulns/{id}로 보완한다.
철회(withdrawn) 레코드는 query API가 반환하지 않으므로 normalize 단계에서 덤프로부터 가져온다.

사용: python data/scripts/collect_osv.py [--refresh]
"""
import argparse
import json
import zipfile

from common import (OSV_DUMP, OSV_DUMP_URL, PROCESSED, RAW, Client, FetchError, download, now, progress,
                    pypi_raw, read_json, read_raw, record_errors, record_run, write_raw)

BATCH_URL = "https://api.osv.dev/v1/querybatch"
VULN_URL = "https://api.osv.dev/v1/vulns/"
QUERIES = RAW / "osv" / "queries.json.gz"
BATCH = 100


def seconds(timestamp):
    return (timestamp or "")[:19]  # query API와 덤프의 소수점 자릿수 차이를 무시


def query(client, names):
    """{name: {status, ids, queried_at, error}}. next_page_token이 있으면 끝까지 조회한다."""
    result = {n: {"status": "ok", "vulns": {}, "queried_at": None, "error": None} for n in names}
    pending = [(n, None) for n in names]
    while pending:
        queries = [{"package": {"name": n, "ecosystem": "PyPI"}, **({"page_token": t} if t else {})}
                   for n, t in pending]
        try:
            _, body = client.json("POST", BATCH_URL, json={"queries": queries})
            answers = body.get("results", [])
            if len(answers) != len(pending):
                raise FetchError(BATCH_URL, "result count mismatch")
        except FetchError as exc:
            for n, _ in pending:  # 일부 페이지만 받은 경우도 성공으로 취급하지 않는다
                result[n].update(status="failed", queried_at=now(), error=exc.reason)
            break
        following = []
        for (n, _), answer in zip(pending, answers):
            answer = answer or {}
            result[n]["queried_at"] = now()
            for vuln in answer.get("vulns", []):
                result[n]["vulns"][vuln["id"]] = vuln.get("modified")
            if answer.get("next_page_token"):
                following.append((n, answer["next_page_token"]))
        pending = following
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    started, client = now(), Client(min_interval=0.1)
    download(client, OSV_DUMP_URL, OSV_DUMP, args.refresh)

    # PyPI에 존재함이 확인된 패키지만 조회한다. OSV는 없는 이름에도 빈 결과를 주기 때문이다.
    names = []
    for target in read_json(PROCESSED / "package_targets.json"):
        path = pypi_raw(target["normalized_name"])
        if path.exists() and read_raw(path)["status"] == 200:
            names.append(target["normalized_name"])
    state = {} if args.refresh or not QUERIES.exists() else read_raw(QUERIES)
    todo = [n for n in names if state.get(n, {}).get("status") != "ok"]
    for start in range(0, len(todo), BATCH):
        state.update(query(client, todo[start:start + BATCH]))
        write_raw(QUERIES, state)
        failed = sum(state[n]["status"] != "ok" for n in todo[:start + BATCH])
        done = min(start + BATCH, len(todo))
        progress("OSV 조회", done, len(todo), done - failed, failed, every=1)

    wanted = {}
    for n in names:
        wanted.update(state[n]["vulns"])
    with zipfile.ZipFile(OSV_DUMP) as archive:
        entries = set(archive.namelist())
        missing = [i for i, modified in sorted(wanted.items()) if f"{i}.json" not in entries
                   or seconds(json.loads(archive.read(f"{i}.json")).get("modified")) != seconds(modified)]
    errors = [{"package": n, "url": BATCH_URL, "reason": state[n]["error"], "at": state[n]["queried_at"]}
              for n in names if state[n]["status"] != "ok"]
    ok = failed = 0
    for i, vuln_id in enumerate(missing, 1):
        path = RAW / "osv" / "vulns" / f"{vuln_id}.json.gz"
        try:
            stale = path.exists() and seconds((read_raw(path)["body"] or {}).get("modified")) < seconds(wanted[vuln_id])
            client.cached(path, VULN_URL + vuln_id, args.refresh or stale, ok=(200,))
            ok += 1
        except FetchError as exc:
            failed += 1
            errors.append({"osv_id": vuln_id, "url": exc.url, "reason": exc.reason, "status": exc.status, "at": now()})
        progress("OSV 상세 보완", i, len(missing), ok, failed)
    record_errors("osv", errors)
    record_run("osv", started, http_requests=client.requests, packages_queried=len(names),
               active_ids=len(wanted), details_from_api=len(missing), failed=len(errors))
    print(f"패키지 {len(names)}, 활성 OSV ID {len(wanted)}, API 보완 {len(missing)}, 실패 {len(errors)}")


if __name__ == "__main__":
    main()
