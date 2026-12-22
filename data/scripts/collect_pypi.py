"""STEP 4. PyPI 패키지 원본 수집 -> raw/pypi/projects/

사용: python data/scripts/collect_pypi.py [--refresh]
"""
import argparse

from common import (PROCESSED, Client, FetchError, now, progress, pypi_raw, pypi_url,
                    read_json, record_errors, record_run)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    started, client = now(), Client()
    targets = read_json(PROCESSED / "package_targets.json")
    errors, ok = [], 0
    for i, target in enumerate(targets, 1):
        name = target["normalized_name"]
        try:
            envelope = client.cached(pypi_raw(name), pypi_url(name), args.refresh)
            if envelope["status"] == 200:
                ok += 1
            else:
                errors.append({"package": name, "url": envelope["url"], "reason": "not_found_on_pypi",
                               "status": envelope["status"], "at": envelope["fetched_at"]})
        except FetchError as exc:
            errors.append({"package": name, "url": exc.url, "reason": exc.reason, "status": exc.status, "at": now()})
        progress("PyPI", i, len(targets), ok, len(errors))
    record_errors("pypi_projects", errors)
    record_run("pypi_projects", started, http_requests=client.requests, targets=len(targets), ok=ok, failed=len(errors))


if __name__ == "__main__":
    main()
