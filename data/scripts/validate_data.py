"""STEP 10. processed 데이터 품질 검증 -> metadata/validation_report.json. 실패가 있으면 종료 코드 1."""
import json
import re
import sys
from collections import Counter

from common import METADATA, PROCESSED, RAW, norm, now, pypi_raw, read_raw, write_json
from osv_records import QUERIES

REQUIRED = ["package_targets", "packages", "package_versions", "dependencies", "vulnerabilities",
            "package_vulnerabilities", "vulnerability_query_status", "fixed_version_metadata"]
OPTIONAL = ["package_popularity", "dependency_graphs", "vulnerability_risk_metadata"]
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
EMAIL = re.compile(r'"(author_email|maintainer_email)"')
checks = []


def check(name, bad, criterion="0건", **facts):
    """bad: 위반 목록 또는 위반 수."""
    count = bad if isinstance(bad, int) else len(bad)
    entry = {"check": name, "criterion": criterion, "passed": count == 0, "violations": count, **facts}
    if count and not isinstance(bad, int):
        entry["examples"] = [str(b)[:200] for b in list(bad)[:10]]
    checks.append(entry)


def duplicates(keys):
    return [k for k, n in Counter(keys).items() if n > 1]


def main():
    data, broken = {}, []
    for path in sorted(PROCESSED.glob("*.json")):
        try:
            data[path.stem] = json.loads(path.read_bytes().decode("utf-8"))
        except ValueError as exc:
            broken.append(f"{path.name}: {exc}")
    check("JSON 파싱·UTF-8 오류", broken)
    check("필수 파일 존재", [f for f in REQUIRED if f not in data], "모두 존재")
    if broken or any(f not in data for f in REQUIRED):
        return finish({})

    targets, packages, versions = data["package_targets"], data["packages"], data["package_versions"]
    dependencies, vulns = data["dependencies"], data["vulnerabilities"]
    links, statuses, fixes = (data["package_vulnerabilities"], data["vulnerability_query_status"],
                              data["fixed_version_metadata"])
    names = {p["normalized_name"] for p in packages}
    version_keys = {(v["package"], v["version"]) for v in versions}
    vuln_by_id = {v["osv_id"]: v for v in vulns}
    target_names = {t["normalized_name"] for t in targets}

    check("고유 패키지 수", int(len(names) < 500), "500개 이상", actual=len(names))
    check("대상 목록 중복", duplicates(t["normalized_name"] for t in targets))
    check("패키지명 중복", duplicates(p["normalized_name"] for p in packages))
    check("PEP 503 정규화 일치", [p["name"] for p in packages if norm(p["name"]) != p["normalized_name"]])
    check("패키지-버전 중복", duplicates((v["package"], v["version"]) for v in versions))
    check("의존성 선언 중복", duplicates((d["package"], d["version"], d["requirement"]) for d in dependencies))
    check("OSV ID 중복", duplicates(v["osv_id"] for v in vulns))
    check("패키지-취약점 연결 중복", duplicates((l["package"], l["osv_id"]) for l in links))
    check("수정 버전 중복", duplicates((f["package"], f["fixed_version"]) for f in fixes))

    check("버전의 패키지 참조", [v["package"] for v in versions if v["package"] not in names])
    check("의존성의 버전 참조", [(d["package"], d["version"]) for d in dependencies if (d["package"], d["version"]) not in version_keys])
    bad = []
    for link in links:
        vuln = vuln_by_id.get(link["osv_id"])
        if link["package"] not in names or vuln is None or not link["affected_indexes"]:
            bad.append((link["package"], link["osv_id"]))
        elif any(norm(vuln["affected"][i]["package"]["name"]) != link["package"] for i in link["affected_indexes"]):
            bad.append((link["package"], link["osv_id"]))
        elif link["withdrawn"] != (vuln["status"] == "withdrawn"):
            bad.append((link["package"], link["osv_id"], "withdrawn"))
    check("패키지-취약점 잘못된 참조", bad)
    linked_ids = {l["osv_id"] for l in links}
    check("연결 없는 취약점", [i for i in vuln_by_id if i not in linked_ids])
    check("PyPI 외 생태계 혼입", [v["osv_id"] for v in vulns if any(a["package"]["ecosystem"] != "PyPI" for a in v["affected"])])
    check("수정 버전의 참조", [(f["package"], f["fixed_version"]) for f in fixes if f["package"] not in names
                        or any(i not in vuln_by_id for i in f["osv_ids"])
                        or (f["pypi_version"] and (f["package"], f["pypi_version"]) not in version_keys)])
    latest = Counter(v["package"] for v in versions if v["is_latest"])
    check("패키지별 최신 버전 1개", [n for n in names if latest[n] != 1])

    check("취약점 조회 상태 전체 기록", target_names ^ {s["package"] for s in statuses}, "대상 전체")
    allowed = {"vulnerabilities_found", "no_known_vulnerabilities", "query_failed", "not_queried"}
    check("조회 상태 값", [s["package"] for s in statuses if s["status"] not in allowed])
    # 원본 API 응답과 대조: 활성 연결 집합이 querybatch 결과와 정확히 같아야 한다.
    # (단, 레코드 자체가 withdrawn이면 제외하며 그 ID는 보고서에 남긴다.)
    withdrawn_ids = {v["osv_id"] for v in vulns if v["status"] == "withdrawn"}
    returned = {n: set(q["vulns"]) for n, q in read_raw(QUERIES).items()}
    active = {}
    for link in links:
        if not link["withdrawn"]:
            active.setdefault(link["package"], set()).add(link["osv_id"])
    check("OSV API 결과와 연결 일치", [(s["package"], s["status"]) for s in statuses
          if s["status"] in ("vulnerabilities_found", "no_known_vulnerabilities")
          and (returned[s["package"]] - withdrawn_ids != active.get(s["package"], set())
               or (s["status"] == "vulnerabilities_found") != bool(active.get(s["package"])))],
          withdrawn_ids_returned_by_query_api=sorted(withdrawn_ids & set().union(*returned.values())))

    check("수정 버전 존재 여부 기록", [(f["package"], f["fixed_version"]) for f in fixes
          if f["existence_status"] not in ("exists", "exists_without_files", "not_found_on_pypi")], "모두 확인됨(조회 실패 0건)",
          status_counts=dict(Counter(f["existence_status"] for f in fixes)))
    # 활성 연결의 fixed 값이 빠짐없이 수정 버전 파일에 있는지
    fix_keys = {(f["package"], f["fixed_version"], i) for f in fixes for i in f["osv_ids"]}
    check("수정 버전 누락", [(l["package"], l["osv_id"]) for l in links if not l["withdrawn"]
          and any((l["package"], v, l["osv_id"]) not in fix_keys for v in l["fixed"])])

    # 원본과 대조: 패키지·최신 버전·릴리스 수
    mismatch = []
    for package in packages:
        raw = read_raw(pypi_raw(package["normalized_name"]))
        info = raw["body"]["info"]
        if (raw["status"] != 200 or info["name"] != package["name"] or info["version"] != package["latest_version"]
                or len(raw["body"]["releases"]) != package["release_count"]):
            mismatch.append(package["name"])
    check("PyPI 원본과 패키지 일치", mismatch)
    bad = []
    for path in (RAW / "pypi" / "versions").glob("*/*.json.gz"):
        raw = read_raw(path)
        if raw["status"] == 200 and (norm(raw["body"]["info"]["name"]) != path.parent.name
                                     or raw["body"]["info"]["version"] != path.name.removesuffix(".json.gz")):
            bad.append(f"{path.parent.name}/{path.name} -> {raw['body']['info']['version']}")
    check("PyPI 버전 원본의 이름·버전 일치", bad)

    detailed = {(v["package"], v["version"]) for v in versions
                if v["detail_source_url"] and UTC.fullmatch(v["detail_collected_at"] or "")}
    check("출처·수집 시점 기록: dependencies(버전 레코드 참조)",
          {(d["package"], d["version"]) for d in dependencies} - detailed, "모두 기록")
    for stem in REQUIRED + [o for o in OPTIONAL if o in data]:
        if stem == "dependencies":
            continue
        rows = data[stem]
        source = "selection_sources" if stem == "package_targets" else "source_url"
        check(f"출처 기록: {stem}", [r for r in rows if not r.get(source)], "모두 기록")
        check(f"수집 시점 기록: {stem}", [r for r in rows if not UTC.fullmatch(r.get("collected_at") or "")
              and not (stem == "vulnerability_query_status" and r["status"] == "not_queried")], "모두 UTC ISO 8601")
    fields = ("released_at", "latest_released_at", "published_at", "modified_at", "withdrawn_at")
    check("날짜 형식", [r[f] for rows in (packages, versions, vulns, fixes) for r in rows for f in fields
                    if r.get(f) and not UTC.fullmatch(r[f])])
    check("작성자 이메일 필드 미포함", sum(len(EMAIL.findall((PROCESSED / f"{s}.json").read_text(encoding="utf-8")))
                                for s in ("packages", "package_versions")))

    if "vulnerability_risk_metadata" in data:
        risk = data["vulnerability_risk_metadata"]
        cves = {c for v in vulns for c in v["cve_ids"]}
        check("CVE 위험 지표 중복·참조", duplicates(r["cve_id"] for r in risk) + [r["cve_id"] for r in risk if r["cve_id"] not in cves])
    if "dependency_graphs" in data:
        graphs = data["dependency_graphs"]
        check("의존성 그래프 엣지 참조", [g["package"] for g in graphs if any(
            not (0 <= e["from"] < len(g["nodes"]) and 0 <= e["to"] < len(g["nodes"])) for e in g["edges"])])
        check("의존성 그래프 중복", duplicates((g["package"], g["version"]) for g in graphs))

    errors_path = METADATA / "collection_errors.json"
    errors = json.loads(errors_path.read_text(encoding="utf-8")) if errors_path.exists() else None
    check("API 실패 내역 파일", int(errors is None), "존재")
    fetched = [v for v in versions if v["detail_status"] == "fetched"]
    unlabeled = [v for v in vulns if not v["severity"] and not any(a.get("severity") for a in v["affected"])]
    finish({
        "counts": {k: len(v) for k, v in data.items()},
        "missing_or_unverified": {
            "packages_license_status": dict(Counter(p["license_status"] for p in packages)),
            "packages_without_requires_python": sum(p["requires_python"] is None for p in packages),
            "packages_requires_dist_not_provided": sum(p["requires_dist"] is None for p in packages),
            "packages_without_repository_url": sum(p["repository_url"] is None for p in packages),
            "versions_invalid_pep440": sum(not v["pep440_valid"] for v in versions),
            # PyPI에 표기만 다르게 별도 등록된 실제 릴리스(예: 0.12.1 / 0.12.01). 원문을 보존한다.
            "versions_pep440_equivalent_spellings": [list(k) for k in duplicates(
                (v["package"], v["pep440_normalized"]) for v in versions if v["pep440_valid"])],
            "versions_without_release_date": sum(v["released_at"] is None for v in versions),
            "versions_yanked_status": dict(Counter(v["yanked_status"] for v in versions)),
            "versions_detail_fetched": len(fetched),
            "versions_requires_dist_not_provided": sum(v["requires_dist_status"] == "not_provided" for v in fetched),
            "dependencies_unparseable": sum(d["parse_status"] != "ok" for d in dependencies),
            "dependencies_outside_dataset": sum(d["in_dataset"] is False for d in dependencies),
            "vulnerabilities_without_cvss": len(unlabeled),
            "vulnerabilities_without_summary": sum(v["summary"] is None for v in vulns),
            "vulnerabilities_without_cve": sum(not v["cve_ids"] for v in vulns),
            "active_links_without_fixed_version": sum(not l["withdrawn"] and l["fixed_version_status"] == "not_provided" for l in links),
        },
        "vulnerability_summary": {
            "active_records": sum(v["status"] == "active" for v in vulns),
            "withdrawn_records": sum(v["status"] == "withdrawn" for v in vulns),
            "malicious_package_records": sum(v["record_type"] == "malicious_package" for v in vulns),
            "distinct_active_alias_groups": len({v["alias_group_id"] for v in vulns if v["status"] == "active"}),
            "query_status": dict(Counter(s["status"] for s in statuses)),
        },
        "unresolved_api_errors": {k: len(v) for k, v in (errors or {}).items()},
    })


def finish(summary):
    passed = all(c["passed"] for c in checks)
    write_json(METADATA / "validation_report.json", {"validated_at": now(), "passed": passed, "checks": checks, **summary})
    for c in checks:
        print("통과" if c["passed"] else "실패", c["check"], c["violations"], c.get("examples", ""))
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("전체 결과:", "통과" if passed else "실패")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
