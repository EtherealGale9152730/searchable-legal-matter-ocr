"""Safe live check for OCR and vector retrieval."""

import os

from openai import OpenAI

from legal_matter_pipeline import configured_client, search_deadline_matters


def main() -> None:
    client = configured_client()
    embeddings = OpenAI(api_key=client.key, base_url="https://api.infrai.cc/v1")
    pdf = os.environ["INFRAI_PDF_BASE64"]
    collection = os.environ.get("INFRAI_COLLECTION", "legal-matter-text")
    text = client.ocr(pdf)
    vector = embeddings.embeddings.create(
        model="text-embedding-3-small", input="signed engagement deadline"
    ).data[0].embedding
    hits = search_deadline_matters(client, collection, vector)
    print({"ocr_characters": len(text), "collection": collection, "matches": len(hits)})


if __name__ == "__main__":
    main()
