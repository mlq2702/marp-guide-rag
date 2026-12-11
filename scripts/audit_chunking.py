import hashlib
import json
import sys
from pathlib import Path
from statistics import mean

from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "indexing"))

from indexer import chunk_document
from preprocessing import clean_document
from token_chunking import chunk_document_token_aware


def main():
    corpus_path = Path(sys.argv[1])
    
    strategy = sys.argv[2] if len(sys.argv) > 2 else "baseline"

    if strategy not in ("baseline", "improved"):
        raise ValueError("Invalid chunking strategy")
    
    raw_data = corpus_path.read_bytes()
    documents = json.loads(raw_data)

    model = SentenceTransformer("all-MiniLM-L6-v2")
    tokenizer = model.tokenizer
    max_tokens = model.max_seq_length

    chunks = []

    for document in documents:
        if strategy == "baseline":
            chunks.extend(chunk_document(document))
        else:
            cleaned_document = clean_document(document)

            chunks.extend(chunk_document_token_aware(
                cleaned_document,
                tokenizer,
                max_tokens=max_tokens,
                overlap=32
            ))

    token_counts = [
        len(tokenizer.encode(
            chunk["text"],
            add_special_tokens=True,
            truncation=False
        ))
        for chunk in chunks
    ]

    oversized = sum(
        count > max_tokens for count in token_counts
    )

    results = {
        "strategy": strategy,
        "corpus_sha256": hashlib.sha256(raw_data).hexdigest(),
        "documents": len(documents),
        "pages": sum(len(d["pages"]) for d in documents),
        "chunks": len(chunks),
        "model_token_limit": max_tokens,
        "min_tokens": min(token_counts),
        "mean_tokens": round(mean(token_counts), 2),
        "max_tokens": max(token_counts),
        "oversized_chunks": oversized,
        "oversized_percentage": round(
            oversized / len(chunks) * 100, 2
        )
    }

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
