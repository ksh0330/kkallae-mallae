"""STEP 7(선택). 인기도 / deps.dev 의존성 그래프 / EPSS·KEV 수집. 필수 데이터 검증 통과 후 실행한다.

사용: python data/scripts/collect_optional.py [popularity] [risk] [graphs] [--refresh] [--retry-missing]
"""
import argparse
from urllib.parse import quote

from common import (PROCESSED, RAW, TOP_RAW, TOP_URL, Client, FetchError, now, progress, read_json, read_raw,
                    record_errors, record_run, write_json, write_raw)

EPSS_URL = "https://api.first.org/data/v1/epss"
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
DEPS_URL = "https://api.deps.dev/v3/systems/pypi/packages/{}/versions/{}:dependencies"


def popularity(args):
    top = read_raw(TOP_RAW)
    rows = [{"package": t["normalized_name"], "download_rank": t["download_rank"],
             "download_count": t["download_count"], "download_period": t["download_period"],
             "status": "ranked" if t["download_rank"] else "not_in_top_15000",
             "source": "Top PyPI Packages (ClickHouse PyPI dataset)", "source_url": TOP_URL,
             "collected_at": top["fetched_at"]} for t in read_json(PROCESSED / "package_targets.json")]
    write_json(PROCESSED / "package_popularity.json", rows)
    print("인기도", len(rows))


def risk(args):
    started, client, errors = now(), Client(min_interval=0.2), []
    cves = sorted({c for v in read_json(PROCESSED / "vulnerabilities.json") for c in v["cve_ids"]})
    state_path = RAW / "risk" / "epss.json.gz"
    state = {} if args.refresh or not state_path.exists() else read_raw(state_path)
    todo = [c for c in cves if c not in state]
    for start in range(0, len(todo), 100):
        chunk = todo[start:start + 100]
        try:
            _, body = client.json("GET", EPSS_URL, params={"cve": ",".join(chunk), "limit": 100})
            found = {d["cve"]: d for d in body["data"]}
            for cve in chunk:
                state[cve] = {"fetched_at": now(), "data": found.get(cve)}
        except FetchError as exc:
            errors.append({"cves": chunk, "url": EPSS_URL, "reason": exc.reason, "status": exc.status, "at": now()})
    write_raw(state_path, state)
    kev = None
    try:
        kev = client.cached(RAW / "risk" / "kev.json.gz", KEV_URL, args.refresh, ok=(200,))
    except FetchError as exc:
        errors.append({"url": KEV_URL, "reason": exc.reason, "status": exc.status, "at": now()})
    listed = {k["cveID"]: k for k in kev["body"]["vulnerabilities"]} if kev else {}
    rows = []
    for cve in cves:
        entry = state.get(cve)
        score, item = (entry or {}).get("data"), listed.get(cve)
        rows.append({
            "cve_id": cve,
            "epss_status": "scored" if score else "not_scored" if entry else "query_failed",
            "epss_score": float(score["epss"]) if score else None,
            "epss_percentile": float(score["percentile"]) if score else None,
            "epss_date": score["date"] if score else None,
            # 미등재는 '악용 사례 없음'이 아니라 KEV 목록에 없다는 뜻이다.
            "kev_status": "query_failed" if kev is None else "listed" if item else "not_listed",
            "kev_date_added": item["dateAdded"] if item else None,
            "kev_ransomware_use": item.get("knownRansomwareCampaignUse") if item else None,
            "kev_catalog_version": kev["body"].get("catalogVersion") if kev else None,
            "source": "FIRST EPSS, CISA KEV", "source_url": [EPSS_URL, KEV_URL],
            "collected_at": entry["fetched_at"] if entry else kev["fetched_at"] if kev else now(),
        })
    write_json(PROCESSED / "vulnerability_risk_metadata.json", rows)
    record_errors("risk", errors)
    record_run("risk", started, http_requests=client.requests, cves=len(cves),
               epss_scored=sum(r["epss_status"] == "scored" for r in rows),
               kev_listed=sum(r["kev_status"] == "listed" for r in rows), failed=len(errors))
    print("CVE", len(cves), "KEV", sum(r["kev_status"] == "listed" for r in rows), "실패", len(errors))


def graphs(args):
    started, client, errors, rows = now(), Client(min_interval=0.1), [], []
    packages = read_json(PROCESSED / "packages.json")
    ok = 0
    for i, package in enumerate(packages, 1):
        name, version = package["normalized_name"], package["latest_version"]
        url = DEPS_URL.format(quote(name, safe=""), quote(version, safe=""))
        row = {"package": name, "version": version, "status": None, "error": None, "direct_count": None,
               "transitive_count": None, "nodes": [], "edges": [], "source": "deps.dev API v3", "source_url": url,
               "collected_at": now()}
        rows.append(row)
        try:
            path = RAW / "depsdev" / f"{name}@{version}.json.gz"
            # 최근 릴리스는 그래프가 늦게 제공되므로 --retry-missing으로 404만 다시 조회할 수 있다.
            retry = args.retry_missing and path.exists() and read_raw(path)["status"] == 404
            envelope = client.cached(path, url, args.refresh or retry)
        except FetchError as exc:
            row.update(status="query_failed", error=exc.reason)
            errors.append({"package": name, "version": version, "url": url, "reason": exc.reason,
                           "status": exc.status, "at": now()})
        else:
            row["collected_at"], body = envelope["fetched_at"], envelope["body"]
            if envelope["status"] == 404:
                row["status"] = "not_provided"
            else:
                ok += 1
                nodes = [{"name": n["versionKey"]["name"], "version": n["versionKey"]["version"],
                          "relation": n["relation"], "errors": n.get("errors", [])} for n in body.get("nodes", [])]
                row.update(
                    status="resolved_with_errors" if body.get("error") or any(n["errors"] for n in nodes) else "resolved",
                    error=body.get("error") or None, nodes=nodes,
                    direct_count=sum(n["relation"] == "DIRECT" for n in nodes),
                    transitive_count=sum(n["relation"] == "INDIRECT" for n in nodes),
                    edges=[{"from": e["fromNode"], "to": e["toNode"], "requirement": e.get("requirement", "")}
                           for e in body.get("edges", [])])
        progress("deps.dev", i, len(packages), ok, len(errors), every=100)
    write_json(PROCESSED / "dependency_graphs.json", rows)
    record_errors("deps_dev", errors)
    record_run("deps_dev", started, http_requests=client.requests, packages=len(rows), ok=ok, failed=len(errors),
               not_provided=sum(r["status"] == "not_provided" for r in rows))


STEPS = {"popularity": popularity, "risk": risk, "graphs": graphs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("steps", nargs="*", help="popularity, risk, graphs (생략 시 전체)")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--retry-missing", action="store_true", help="deps.dev 미제공(404) 항목만 재조회")
    args = parser.parse_args()
    unknown = set(args.steps) - set(STEPS)
    if unknown:
        parser.error(f"알 수 없는 단계: {unknown}")
    for step in args.steps or STEPS:
        STEPS[step](args)


if __name__ == "__main__":
    main()
