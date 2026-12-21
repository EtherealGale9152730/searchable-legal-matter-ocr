"""OCR and retrieval workflow for a small legal matter intake service."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib import request


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    document_name: str
    pdf: str
    deadline: str


@dataclass(frozen=True)
class SearchHit:
    matter_id: str
    document_name: str
    text: str
    deadline: str


def _envelope(response: Any) -> dict[str, Any]:
    """Decode the business envelope before interpreting the HTTP status."""
    body = json.loads(response.read().decode("utf-8"))
    if not body.get("ok"):
        error = body.get("error") or {}
        raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status)
    if response.status >= 400:
        raise RuntimeError(f"Unexpected HTTP status: {response.status}")
    return body


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc", transport: Callable[..., Any] = request.urlopen):
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.transport = transport

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(3):
            req = request.Request(self.base_url + path, data=data, headers=headers, method="POST")
            try:
                return _envelope(self.transport(req, timeout=30))
            except Exception as exc:
                response = getattr(exc, "fp", None)
                status = getattr(exc, "code", None)
                if status != 429 or attempt == 2:
                    if response is not None:
                        return _envelope(response)
                    raise
                retry_after = getattr(exc, "headers", {}).get("Retry-After", "")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
        raise RuntimeError("retry loop ended unexpectedly")

    def ocr(self, pdf: str) -> str:
        result = self.post("/v1/pdf/ocr", {"pdf": pdf, "lang": "eng", "quality": "quality"})
        return str(result["data"]["text"])

    def upsert(self, collection: str, vector: list[float], metadata: dict[str, str]) -> None:
        self.post("/v1/vector/upsert", {"collection": collection, "vectors": [{"id": metadata["matter_id"], "embedding": vector, "metadata": metadata}]})

    def query(self, collection: str, vector: list[float], top_k: int) -> list[dict[str, Any]]:
        result = self.post("/v1/vector/query", {"collection": collection, "embedding": vector, "top_k": top_k, "include_metadata": True})
        return list(result["data"])


def intake_document(client: InfraiClient, intake: MatterIntake, embedding: list[float], collection: str) -> SearchHit:
    text = client.ocr(intake.pdf)
    client.upsert(collection, embedding, {"matter_id": intake.matter_id, "document_name": intake.document_name, "deadline": intake.deadline, "text": text})
    return SearchHit(intake.matter_id, intake.document_name, text, intake.deadline)


def search_deadline_matters(client: InfraiClient, collection: str, query_embedding: list[float], top_k: int = 5) -> list[dict[str, Any]]:
    return client.query(collection, query_embedding, top_k)


def configured_client() -> InfraiClient:
    key = os.environ["INFRAI_API_KEY"]
    return InfraiClient(key)
