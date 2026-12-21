import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str | None = None):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = (base_url or os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc")).rstrip("/")

    def request(self, method: str, path: str, *, query: dict[str, str] | None = None,
                body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        payload = None if body is None else json.dumps(body).encode()
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(4):
            try:
                request = urllib.request.Request(url, data=payload, headers=headers, method=method)
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
                if status == 429 and attempt < 3:
                    time.sleep(float(retry_after or 2 ** attempt))
                    continue
            except urllib.error.URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc
                time.sleep(2 ** attempt)
                continue
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope.get("data") or {}
        raise RuntimeError("Infrai request could not be completed")

    def ensure_zone(self, domain: str) -> str:
        try:
            return self.request("GET", "/v1/dns/domain/get", query={"domain": domain})["zone_id"]
        except InfraiError:
            return self.request("POST", "/v1/dns/domain/add", body={"domain": domain})["zone_id"]

    def add_tenant_record(self, zone_id: str, hostname: str, target: str, request_id: str) -> dict[str, Any]:
        return self.request("PUT", "/v1/dns/record/upsert", body={
            "zone_id": zone_id, "record_type": "CNAME", "name": hostname,
            "content": target, "metadata": {"idempotency_key": request_id},
        })

    def signed_document(self, bucket: str, key: str, request_id: str) -> dict[str, Any]:
        # The capability name is storage.object.presign.
        return self.request("POST", f"/v1/storage/object/presign/{bucket}/{key}", body={
            "op": "get", "expires_seconds": 900, "idempotency_key": request_id,
        })
