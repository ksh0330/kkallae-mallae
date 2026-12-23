"""STEP 3. 수집 대상 패키지 선정 -> processed/package_targets.json

사용: python data/scripts/collect_targets.py [--top 1000] [--vulnerable 200] [--refresh]
"""
import argparse
import json
import zipfile
from collections import defaultdict

from common import (OSV_DUMP, OSV_DUMP_URL, PROCESSED, TOP_RAW, TOP_URL, Client,
                    download, norm, now, record_run, write_json)

# 분야별 포함 보장 목록. 분야 배정은 팀의 선정 기준이며 외부 출처의 분류가 아니다.
CATEGORY_SEEDS = {
    "web": "django flask fastapi starlette djangorestframework tornado bottle pyramid sanic aiohttp "
           "jinja2 werkzeug gunicorn uvicorn django-cors-headers django-filter django-allauth",
    "ai_ml": "tensorflow torch scikit-learn keras transformers xgboost lightgbm langchain openai anthropic "
             "sentence-transformers huggingface-hub onnx mlflow nltk spacy gradio",
    "data": "numpy pandas scipy polars pyarrow matplotlib seaborn plotly bokeh dask streamlit notebook "
            "jupyterlab openpyxl statsmodels",
    "network_http": "requests urllib3 httpx httplib2 websockets paramiko dnspython scapy grpcio pyzmq twisted",
    "auth_security": "cryptography pyjwt authlib python-jose passlib bcrypt pyopenssl oauthlib pynacl "
                     "pycryptodome djangorestframework-simplejwt itsdangerous",
    "database": "sqlalchemy psycopg2 psycopg2-binary psycopg pymysql redis pymongo elasticsearch alembic peewee "
                "mysqlclient asyncpg mysql-connector-python",
    "test_dev": "pytest tox coverage black flake8 mypy pylint ruff pre-commit hypothesis ipython poetry nox bandit "
                "pip-audit",
    "utility": "click rich pyyaml pillow python-dateutil lxml beautifulsoup4 celery pydantic attrs tqdm "
               "python-dotenv markdown babel psutil",
}


def vulnerable_packages():
    """OSV PyPI 덤프에서 철회되지 않은 취약점이 있는 패키지별 레코드 수.

    MAL-(악성 패키지) 레코드만 있는 이름은 대부분 PyPI에서 삭제된 패키지이므로
    선정 근거로 쓰지 않는다. 선정된 패키지의 MAL 레코드는 STEP 5에서 그대로 수집된다.
    """
    counts = defaultdict(int)
    with zipfile.ZipFile(OSV_DUMP) as archive:
        for entry in archive.namelist():
            record = json.loads(archive.read(entry))
            if record.get("withdrawn") or record["id"].startswith("MAL-"):
                continue
            for name in {norm(a["package"]["name"]) for a in record.get("affected", [])
                         if a.get("package", {}).get("ecosystem") == "PyPI"}:
                counts[name] += 1
    return counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=1000)
    parser.add_argument("--vulnerable", type=int, default=200)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    started, client = now(), Client()

    top = client.cached(TOP_RAW, TOP_URL, args.refresh, ok=(200,))
    dump = download(client, OSV_DUMP_URL, OSV_DUMP, args.refresh)
    ranked, original = {}, {}
    for position, row in enumerate(top["body"]["rows"], 1):
        key = norm(row["project"])
        ranked.setdefault(key, (position, row["download_count"]))
        original.setdefault(key, row["project"])
    vulnerable = vulnerable_packages()

    reasons = defaultdict(list)
    for key, (position, _) in ranked.items():
        if position <= args.top:
            reasons[key].append("popular")
    seeds = 0
    for category, names in CATEGORY_SEEDS.items():
        for name in names.split():
            seeds += 1
            reasons[norm(name)].append(f"category:{category}")
            original.setdefault(norm(name), name)
    # 다운로드 순위가 높은 순으로, 아직 대상이 아닌 취약 패키지를 추가한다.
    extra = sorted((n for n in vulnerable if n in ranked and n not in reasons), key=lambda n: ranked[n][0])
    for name in extra[:args.vulnerable]:
        reasons[name].append("vulnerable")

    period = {"kind": "previous_calendar_month", "source_last_update": top["body"]["last_update"]}
    rows = []
    for key in sorted(reasons, key=lambda n: (ranked.get(n, (10 ** 9,))[0], n)):
        position, downloads = ranked.get(key, (None, None))
        sources = []
        if position:
            sources.append(TOP_URL)
        if key in vulnerable:
            sources.append(OSV_DUMP_URL)
        rows.append({
            "name": original[key], "normalized_name": key,
            "selection_sources": sources, "selection_reasons": reasons[key],
            "download_rank": position, "download_count": downloads,
            "download_period": period if position else None,
            "osv_dump_record_count": vulnerable.get(key, 0),
            "collected_at": top["fetched_at"],
        })
    write_json(PROCESSED / "package_targets.json", rows)
    selected = sum(len(v) for v in reasons.values())
    facts = {"targets": len(rows), "popular": sum("popular" in v for v in reasons.values()),
             "category_seeds": seeds, "added_vulnerable": sum("vulnerable" in v for v in reasons.values()),
             "category_only": sum(all(r.startswith("category:") for r in v) for v in reasons.values()),
             "with_osv_records": sum(r["osv_dump_record_count"] > 0 for r in rows),
             "duplicates_merged": selected - len(rows), "osv_dump": dump}
    record_run("targets", started, http_requests=client.requests, **facts)
    print(json.dumps(facts, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
