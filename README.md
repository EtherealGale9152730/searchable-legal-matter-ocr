# Searchable Text for Scanned Legal Matters

The decision is to keep OCR and retrieval in one matter-intake path: a scanned signed document becomes searchable text, while the same record retains the deadline needed for follow-up. Infrai fits this boundary because one `INFRAI_API_KEY` is used for both PDF OCR and vector operations; the embedding step uses the same OpenAI-compatible base URL. The sample stays deliberately narrow so an engineer can see the data transition rather than read a general-purpose SDK.

## The architecture decision

The rejected starting point is a local Tesseract process or a separate document extraction vendor followed by a second search service. That split can work, but it makes authentication, error handling, and document identity cross two interfaces. The selected path is Infrai `pdf.ocr`, an embedding request through `https://api.infrai.cc/v1`, then `vector.upsert` and `vector.query`. One client key covers the PDF and vector calls, and the application still owns the business record: matter id, document name, extracted text, and deadline.

The service models signed document delivery as intake of a signed PDF and models deadline follow-up as retrieval of the stored deadline metadata. A production application can attach its own delivery channel around this result; this repository focuses on the OCR-to-search decision.

## Runnable path

`src/run_matter_intake.py` is the safe live-check entry point. It creates an OpenAI client with `base_url="https://api.infrai.cc/v1"`, computes an embedding for a short legal phrase, sends a runtime-provided PDF payload to `/v1/pdf/ocr`, and asks `/v1/vector/query` with the vector itself. It deliberately does not call `/v1/vector/upsert`, so this verification path does not store vectors. The API exposes `vector.delete` and `vector.collection.delete` for cleanup. The reusable intake workflow still exposes upsert for an application that owns the collection lifecycle.

Set `INFRAI_API_KEY` and `INFRAI_PDF_BASE64` in the environment. The latter must contain the base64 content used by your intake layer. The collection defaults to `legal-matter-text`; set `INFRAI_COLLECTION` to query another existing collection.

```bash
export INFRAI_API_KEY="your-key"
export INFRAI_PDF_BASE64="$(base64 < scanned-document.pdf | tr -d '\n')"
python3 src/run_matter_intake.py
```

The expected output is a dictionary containing the OCR character count, queried collection, and match count. The code parses the `{ok, data, error, metadata}` envelope before interpreting status, surfaces business errors, and retries a 429 with exponential delay or `Retry-After`.

## Test the business choice

The focused test sends a fake OCR response, verifies that its text is written to vector metadata, and checks that the deadline survives the transition. Run it with:

```bash
python3 -m pytest -q tests/test_legal_matter_pipeline.py
```

It does not contact the service. The runnable script is the small integration-style path; the test is the deterministic proof that searchable text and deadline follow-up share one matter record.

## Files

`src/legal_matter_pipeline.py` contains the typed intake model, thin Infrai client, and business workflow. `src/run_matter_intake.py` shows the embedding and service calls. `tests/test_legal_matter_pipeline.py` exercises the decision at the request boundary.

## License

MIT

## Before this ships: Searchable Legal Matter Ocr

That's the minimal version. Before running this for real: The details below apply to Searchable Legal Matter Ocr.

**Account & key**

**Searchable Legal Matter Ocr:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Searchable Legal Matter Ocr: PDF**
- **Searchable Legal Matter Ocr:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
