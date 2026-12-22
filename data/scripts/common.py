"""수집 스크립트 공통 기능: 경로, HTTP 재시도, 원본 캐시, 오류 기록, JSON 저장."""
import gzip
import json
import os
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests
from packaging.utils import canonicalize_name

DATA = Path(__file__).resolve().parent.parent
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
METADATA = DATA / "metadata"

OSV_DUMP_URL = "https://osv-vulnerabilities.storage.googleapis.com/PyPI/all.zip"
OSV_DUMP = RAW / "osv" / "PyPI-all.zip"
TOP_URL = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"
TOP_RAW = RAW / "top-pypi-packages.json.gz"

# 연락처 등 개인 정보는 넣지 않는다. 필요하면 환경 변수로 지정한다.
USER_AGENT = os.environ.get("COLLECTOR_USER_AGENT", "python-dependency-dataset-collector/1.0")
TIMEOUT = (10, 90)
MAX_ATTEMPTS = 5
MAX_WAIT = 120


class FetchError(Exception):
    def __init__(self, url, reason, status=None):
        super().__init__(f"{reason} ({url})")
        self.url, self.reason, self.status = url, reason, status


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(name):
    """PEP 503 정규화."""
    return canonicalize_name(name)


def write_atomic(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(blob)
    os.replace(tmp, path)


def write_json(path, value):
    """list는 레코드당 한 줄로 저장한다(유효한 JSON 배열이면서 diff·용량에 유리)."""
    if isinstance(value, list):
        rows = ",\n".join(json.dumps(v, ensure_ascii=False, separators=(",", ":")) for v in value)
        text = f"[\n{rows}\n]\n" if rows else "[]\n"
    else:
        text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    # 원본 텍스트에 짝 없는 surrogate가 있어도 UTF-8로 저장되도록 한다.
    write_atomic(path, text.encode("utf-8", "replace"))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_raw(path, envelope):
    blob = json.dumps(envelope, ensure_ascii=False).encode("utf-8", "replace")
    write_atomic(path, gzip.compress(blob, mtime=0))


def read_raw(path):
    return json.loads(gzip.decompress(path.read_bytes()))


class Client:
    """직렬 요청 + 최소 간격 + 제한적 재시도(지수 백오프, Retry-After)."""

    def __init__(self, min_interval=0.3):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.min_interval = min_interval
        self.last = 0.0
        self.requests = 0

    @staticmethod
    def _retry_after(response):
        value = response.headers.get("Retry-After")
        if not value:
            return None
        try:
            return float(value)
        except ValueError:
            pass
        try:
            return max(0.0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError):
            return None

    def request(self, method, url, ok=(200,), **kwargs):
        reason, status = "unknown", None
        for attempt in range(MAX_ATTEMPTS):
            time.sleep(max(0.0, self.last + self.min_interval - time.monotonic()))
            wait = None
            try:
                self.requests += 1
                self.last = time.monotonic()  # 간격은 요청 시작 시점 기준
                response = self.session.request(method, url, timeout=TIMEOUT, **kwargs)
                status = response.status_code
                if status in ok:
                    return response
                reason = f"HTTP {status}"
                if status != 429 and status < 500:
                    break  # 재시도해도 달라지지 않는 오류
                wait = self._retry_after(response)
            except requests.RequestException as exc:
                reason, status = type(exc).__name__, None
            if attempt < MAX_ATTEMPTS - 1:
                backoff = 2 ** attempt + random.random()
                time.sleep(min(MAX_WAIT, max(wait or 0, backoff)))
        raise FetchError(url, reason, status)

    def json(self, method, url, ok=(200,), **kwargs):
        response = self.request(method, url, ok=ok, **kwargs)
        try:
            return response.status_code, response.json()
        except ValueError:
            if response.status_code == 404:
                return 404, None
            raise FetchError(url, "invalid JSON", response.status_code)

    def cached(self, path, url, refresh=False, ok=(200, 404)):
        """원본 캐시가 있으면 재요청하지 않는다. 실패는 캐시하지 않아 다음 실행 때 재시도된다."""
        if path.exists() and not refresh:
            return read_raw(path)
        status, body = self.json("GET", url, ok=ok)
        envelope = {"url": url, "fetched_at": now(), "status": status, "body": body}
        write_raw(path, envelope)
        return envelope


def download(client, url, path, refresh=False):
    """바이너리 다운로드. 수집 시점·ETag를 옆 파일(.meta.json)에 남긴다."""
    meta = path.with_name(path.name + ".meta.json")
    if path.exists() and meta.exists() and not refresh:
        return read_json(meta)
    response = client.request("GET", url)
    write_atomic(path, response.content)
    info = {"url": url, "fetched_at": now(), "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"), "size": len(response.content)}
    write_json(meta, info)
    return info


def pypi_url(name, version=None):
    middle = f"{name}/{version}" if version else name
    return f"https://pypi.org/pypi/{middle}/json"


def pypi_raw(name, version=None):
    if version is None:
        return RAW / "pypi" / "projects" / f"{name}.json.gz"
    # '!'(epoch), '+'(local) 등은 파일명으로 허용되며 '/'는 PyPI 버전에 올 수 없다.
    return RAW / "pypi" / "versions" / name / f"{version}.json.gz"


def record_errors(stage, errors):
    """단계별 '현재 남아 있는' 실패만 유지한다. 재실행으로 해소되면 사라진다."""
    path = METADATA / "collection_errors.json"
    state = read_json(path) if path.exists() else {}
    state[stage] = errors
    write_json(path, dict(sorted(state.items())))


def record_run(stage, started, **facts):
    """단계별 첫 실행/최근 실행 기록. 캐시만 쓴 재실행이 최초 수집 기록을 덮지 않는다."""
    path = METADATA / "collection_metadata.json"
    state = read_json(path) if path.exists() else {"stages": {}}
    run = {"started_at": started, "finished_at": now(), **facts}
    entry = state["stages"].setdefault(stage, {})
    if facts.get("http_requests"):
        entry["last_run_with_requests"] = run
    entry["last_run"] = run
    write_json(path, state)


def progress(label, i, total, ok, failed, every=50):
    if i % every == 0 or i == total:
        print(f"[{label}] {i}/{total} 성공 {ok} 실패 {failed}", flush=True)
