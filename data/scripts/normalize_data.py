"""STEP 8~9. raw/ 원본을 정규화해 processed/*.json 생성. 네트워크를 사용하지 않는다.

같은 원본이면 항상 같은 결과를 만든다(전체 재생성이므로 재실행해도 중복이 쌓이지 않는다).
누락 값은 추정하지 않고 null 또는 명시적 상태로 남긴다.
"""
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from packaging.requirements import InvalidRequirement, Requirement

from common import PROCESSED, norm, now, pypi_raw, read_json, read_raw, record_run, write_json
from osv_records import QUERIES, Releases, load_records, parse, pypi_affected, verified_targets, version_events

REPO_HOSTS = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org"}
REPO_LABELS = {"source", "source code", "sourcecode", "repository", "code", "github", "gitlab", "repo"}


def utc(value):
    """날짜를 초 단위 UTC ISO 8601(Z)로 통일. 값이 없거나 해석 불가하면 null."""
    if not value:
        return None
    text = re.sub(r"(\.\d{6})\d+", r"\1", value).replace("Z", "+00:00")
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def repository(info):
    """(URL, 근거 라벨). 저장소 호스트 주소이거나 저장소 라벨이 붙은 URL만 인정한다."""
    urls = dict(info.get("project_urls") or {})
    if info.get("home_page"):
        urls.setdefault("home_page", info["home_page"])

    def is_repo(url):
        parts = urlsplit(url)
        host = (parts.hostname or "").removeprefix("www.")
        return host in REPO_HOSTS and len([p for p in parts.path.split("/") if p]) == 2

    labelled = [(l, u) for l, u in urls.items() if l.strip().lower() in REPO_LABELS and u]
    for label, url in labelled + list(urls.items()):
        if url and is_repo(url):
            return url, label
    return (labelled[0][1], labelled[0][0]) if labelled else (None, None)


def license_status(info):
    if info.get("license_expression"):
        return "expression"
    if (info.get("license") or "").strip():
        return "free_text"
    if any(c.startswith("License ::") for c in info.get("classifiers") or []):
        return "classifier_only"
    return "unknown"


def version_row(name, version, files, source_url, collected_at):
    uploads = sorted(filter(None, (utc(f.get("upload_time_iso_8601")) for f in files)))
    yanked = [f for f in files if f.get("yanked")]
    python = sorted({f["requires_python"] for f in files if f.get("requires_python")})
    parsed = parse(version)
    return {
        "package": name, "version": version,
        "pep440_valid": parsed is not None, "pep440_normalized": str(parsed) if parsed else None,
        "is_prerelease": parsed.is_prerelease if parsed else None, "is_latest": False,
        "released_at": uploads[0] if uploads else None,
        "requires_python": python[0] if len(python) == 1 else None,
        "requires_python_values": python,
        "file_count": len(files), "yanked_file_count": len(yanked),
        # PEP 592의 yanked는 파일 단위다. 전부/일부/없음/파일 없음을 구분한다.
        "yanked_status": ("no_files" if not files else "all" if len(yanked) == len(files)
                          else "partial" if yanked else "none"),
        "yanked_reasons": sorted({f["yanked_reason"] for f in yanked if f.get("yanked_reason")}),
        "detail_status": "not_fetched", "requires_dist_status": "not_fetched", "dependency_count": None,
        # 상세 응답(requires_dist)의 출처. dependencies.json은 (package, version)으로 이 값을 참조한다.
        "detail_source_url": None, "detail_collected_at": None,
        "source_url": source_url, "collected_at": collected_at,
    }


def dependency_rows(name, version, requires_dist, targets):
    seen = set()
    for raw in requires_dist or []:
        if raw in seen:
            continue
        seen.add(raw)
        row = {"package": name, "version": version, "requirement": raw, "parse_status": "ok",
               "dependency_name": None, "dependency_normalized_name": None, "specifier": None, "extras": [],
               "marker": None, "is_optional_extra": None, "url": None, "in_dataset": None}
        try:
            req = Requirement(raw)
            marker = str(req.marker) if req.marker else None
            row.update(dependency_name=req.name, dependency_normalized_name=norm(req.name),
                       specifier=str(req.specifier), extras=sorted(req.extras), marker=marker,
                       is_optional_extra=bool(marker and re.search(r"\bextra\b", marker)), url=req.url,
                       in_dataset=norm(req.name) in targets)
        except InvalidRequirement:
            row["parse_status"] = "invalid_requirement"
        yield row


def alias_groups(records):
    """aliases로 이어진 레코드를 같은 취약점 그룹으로 묶는다(related는 묶지 않는다)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for vuln_id, (record, _, _) in records.items():
        for alias in record.get("aliases", []):
            a, b = find(vuln_id), find(alias)
            if a != b:
                parent[max(a, b)] = min(a, b)
    members = {}
    for vuln_id in records:
        members.setdefault(find(vuln_id), []).append(vuln_id)
    return {i: (min(ids), len(ids)) for ids in members.values() for i in ids}


def main():
    started = now()
    target_rows = read_json(PROCESSED / "package_targets.json")
    targets = {t["normalized_name"] for t in target_rows}
    names = verified_targets()
    packages, versions, dependencies, releases = [], {}, [], {}
    dropped_requirements = 0

    for name in names:
        envelope = read_raw(pypi_raw(name))
        body, at, url = envelope["body"], envelope["fetched_at"], envelope["url"]
        info, releases[name] = body["info"], Releases(body)
        repo, repo_label = repository(info)
        for version, files in releases[name].files.items():
            versions[(name, version)] = version_row(name, version, files, url, at)
        latest = versions.setdefault((name, info["version"]),
                                     version_row(name, info["version"], body.get("urls") or [], url, at))
        latest["is_latest"] = True
        packages.append({
            "name": info["name"], "normalized_name": name, "summary": info.get("summary") or None,
            "latest_version": info["version"], "latest_released_at": latest["released_at"],
            "release_count": len(releases[name].files), "requires_python": info.get("requires_python") or None,
            "requires_dist": info.get("requires_dist"),
            "license": info.get("license") or None, "license_expression": info.get("license_expression") or None,
            "license_classifiers": [c for c in info.get("classifiers") or [] if c.startswith("License ::")],
            "license_status": license_status(info),
            "keywords": info.get("keywords") or None,
            "classifiers": [c for c in info.get("classifiers") or [] if not c.startswith("License ::")],
            "project_url": info.get("project_url") or info.get("package_url"),
            "home_page": info.get("home_page") or None, "project_urls": info.get("project_urls"),
            "repository_url": repo, "repository_url_source": repo_label,
            "latest_yanked": info.get("yanked"), "latest_yanked_reason": info.get("yanked_reason"),
            "source": "PyPI JSON API", "source_url": url, "collected_at": at,
        })

        details = [(info["version"], envelope)]
        folder = pypi_raw(name, "x").parent
        for path in sorted(folder.glob("*.json.gz")) if folder.exists() else []:
            version = path.name.removesuffix(".json.gz")
            if version != info["version"]:
                details.append((version, read_raw(path)))
        for version, detail in details:
            if detail["status"] != 200:
                continue  # 존재하지 않는 버전은 fixed_version_metadata에만 기록한다
            row = versions.setdefault((name, version), version_row(
                name, version, detail["body"].get("urls") or [], detail["url"], detail["fetched_at"]))
            requires = detail["body"]["info"].get("requires_dist")
            rows = list(dependency_rows(name, version, requires, targets))
            dropped_requirements += len(requires or []) - len(rows)
            dependencies += rows
            row.update(detail_status="fetched", detail_source_url=detail["url"],
                       detail_collected_at=detail["fetched_at"],
                       dependency_count=len(rows) if requires is not None else None,
                       requires_dist_status="provided" if requires is not None else "not_provided")
            if row["requires_python"] is None and not row["requires_python_values"]:
                row["requires_python"] = detail["body"]["info"].get("requires_python") or None

    records = load_records(names)
    groups = alias_groups(records)
    vulnerabilities, links, fixes = [], [], {}
    verified = set(names)
    for vuln_id in sorted(records):
        record, url, at = records[vuln_id]
        aliases = record.get("aliases", [])
        group, size = groups[vuln_id]
        withdrawn = utc(record.get("withdrawn"))
        others = [a for a in record.get("affected", []) if (a.get("package") or {}).get("ecosystem") != "PyPI"]
        affected = [a for _, _, a in pypi_affected(record)]
        vulnerabilities.append({
            "osv_id": vuln_id, "record_type": "malicious_package" if vuln_id.startswith("MAL-") else "vulnerability",
            "status": "withdrawn" if withdrawn else "active",
            "aliases": aliases,
            "cve_ids": sorted({i for i in [vuln_id, *aliases] if i.startswith("CVE-")}),
            "ghsa_ids": sorted({i for i in [vuln_id, *aliases] if i.startswith("GHSA-")}),
            "alias_group_id": group, "alias_group_size": size, "related": record.get("related", []),
            "summary": record.get("summary") or None, "details": record.get("details") or None,
            "severity": record.get("severity", []),
            "severity_label": (record.get("database_specific") or {}).get("severity"),
            "cwe_ids": (record.get("database_specific") or {}).get("cwe_ids", []),
            # affected/ranges/events는 OSV 원문 구조 그대로 둔다(PyPI 항목).
            "affected": affected,
            "other_ecosystem_packages": [a["package"] for a in others if a.get("package")],
            "published_at": utc(record.get("published")), "modified_at": utc(record.get("modified")),
            "withdrawn_at": withdrawn, "references": record.get("references", []),
            "schema_version": record.get("schema_version"),
            "source": "OSV.dev", "source_url": url, "record_url": f"https://osv.dev/vulnerability/{vuln_id}",
            "collected_at": at,
        })
        merged = {}
        for position, (_, name, item) in enumerate(pypi_affected(record)):
            if name in verified:
                merged.setdefault(name, []).append((position, item))
        for name, items in sorted(merged.items()):
            def values(kind):
                return list(dict.fromkeys(v for _, item in items for v in version_events(item, kind)))
            fixed = values("fixed")
            listed = {v for _, item in items for v in item.get("versions", [])}
            links.append({
                "package": name, "osv_id": vuln_id, "alias_group_id": group, "withdrawn": bool(withdrawn),
                # vulnerabilities.json 해당 레코드의 affected 배열 위치
                "affected_indexes": [p for p, _ in items],
                "introduced": values("introduced"), "fixed": fixed,
                "last_affected": values("last_affected"), "limit": values("limit"),
                "affected_version_count": len(listed),
                "affected_versions_on_pypi_count": sum(releases[name].match(v) is not None for v in listed),
                "fixed_version_status": "provided" if fixed else "not_provided",
                "severity": [s for _, item in items for s in item.get("severity", [])],
                "source_url": url, "collected_at": at,
            })
            if not withdrawn:
                for version in fixed:
                    fixes.setdefault((name, version), []).append(vuln_id)

    fixed_rows = []
    for (name, version), ids in sorted(fixes.items()):
        matched = releases[name].match(version)
        path = pypi_raw(name, matched or version)
        project = read_raw(pypi_raw(name))
        detail = read_raw(path) if path.exists() else None
        if matched is None and detail and detail["status"] == 200:
            matched = detail["body"]["info"]["version"]
        row = versions.get((name, matched)) if matched else None
        if row:
            status = "exists" if row["file_count"] else "exists_without_files"
        elif detail and detail["status"] == 404:
            status = "not_found_on_pypi"
        else:
            status = "query_failed"
        fixed_rows.append({
            "package": name, "fixed_version": version, "osv_ids": sorted(set(ids)),
            "existence_status": status, "pypi_version": matched if row else None,
            "match_type": None if not row else "exact" if matched == version else "pep440_equivalent",
            "pep440_valid": parse(version) is not None,
            "released_at": row["released_at"] if row else None,
            "requires_python": row["requires_python"] if row else None,
            "yanked_status": row["yanked_status"] if row else None,
            "detail_status": row["detail_status"] if row else None,
            "requires_dist_status": row["requires_dist_status"] if row else None,
            "source_url": (detail or project)["url"], "collected_at": (detail or project)["fetched_at"],
        })

    state = read_raw(QUERIES) if QUERIES.exists() else {}
    linked, link_withdrawn = {}, {}
    for link in links:
        bucket = link_withdrawn if link["withdrawn"] else linked
        bucket.setdefault(link["package"], []).append(link["osv_id"])
    statuses = []
    for target in target_rows:
        name = target["normalized_name"]
        entry = state.get(name) if name in verified else None
        # query API가 철회된 레코드를 반환하는 사례가 있어 레코드의 withdrawn 값을 우선한다.
        found = [i for i in entry["vulns"] if not (i in records and records[i][0].get("withdrawn"))] if entry else []
        if entry is None:
            status, reason = "not_queried", ("package_not_verified_on_pypi" if name not in verified else "no_query_record")
        elif entry["status"] != "ok":
            status, reason = "query_failed", entry["error"]
        else:
            status, reason = ("vulnerabilities_found" if found else "no_known_vulnerabilities"), None
        succeeded = status in ("vulnerabilities_found", "no_known_vulnerabilities")
        statuses.append({
            "package": name, "status": status, "reason": reason,
            "active_osv_record_count": len(found) if succeeded else None,
            "distinct_alias_group_count": len({groups[i][0] for i in found if i in groups}) if succeeded else None,
            "withdrawn_osv_record_count": len(link_withdrawn.get(name, [])) if succeeded else None,
            "source": "OSV.dev", "source_url": "https://api.osv.dev/v1/querybatch",
            "collected_at": entry["queried_at"] if entry else None,
        })

    version_rows = [versions[k] for k in sorted(versions, key=lambda k: (
        k[0], versions[k]["released_at"] or "", k[1]))]
    outputs = {"packages": packages, "package_versions": version_rows, "dependencies": dependencies,
               "vulnerabilities": vulnerabilities, "package_vulnerabilities": links,
               "vulnerability_query_status": statuses, "fixed_version_metadata": fixed_rows}
    for stem, rows in outputs.items():
        write_json(PROCESSED / f"{stem}.json", rows)
    counts = {k: len(v) for k, v in outputs.items()}
    record_run("normalize", started, counts=counts, duplicate_requirements_removed=dropped_requirements)
    print(counts, "중복 의존성 선언 제거", dropped_requirements)


if __name__ == "__main__":
    main()
