import io
import json

from src.legal_matter_pipeline import InfraiClient, MatterIntake, intake_document


class FakeResponse:
    def __init__(self, body):
        self.status = 200
        self._body = json.dumps({"ok": True, "data": body, "error": None, "metadata": {}}).encode()

    def read(self):
        return self._body


def test_ocr_text_is_stored_with_deadline_metadata():
    calls = []

    def transport(req, timeout):
        payload = json.loads(req.data)
        calls.append((req.full_url, payload))
        if req.full_url.endswith("/v1/pdf/ocr"):
            return FakeResponse({"text": "The signed engagement must be returned before the deadline."})
        return FakeResponse([])

    client = InfraiClient("test-key", transport=transport)
    result = intake_document(client, MatterIntake("m-1", "engagement.pdf", "pdf-bytes", "2026-12-15"), [0.2, 0.8], "matter-text")

    assert result.text.startswith("The signed engagement")
    assert calls[0][0].endswith("/v1/pdf/ocr")
    assert calls[0][1]["quality"] == "quality"
    assert calls[1][0].endswith("/v1/vector/upsert")
    assert calls[1][1]["vectors"][0]["metadata"]["deadline"] == "2026-12-15"
