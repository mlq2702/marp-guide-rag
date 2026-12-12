import hashlib
import json
import sys
import uuid
from pathlib import Path

from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "indexing"))

from indexer import chunk_document, generate_embeddings
from preprocessing import clean_document, remove_cover_page
from token_chunking import chunk_document_token_aware
from sentence_chunking import chunk_document_sentence_aware

def normalise(text):
    return " ".join(text.casefold().split())


def matches_evidence(chunk, evidence):
    #checks that the chunk comes from the correct document
    return (
        chunk["document_id"] == evidence["document_id"]
        and chunk["content_hash"] == evidence["content_hash"]
        and chunk["page_number"] == evidence["page_number"]
        and normalise(evidence["anchor"]) in normalise(chunk["text"])
    )


def evaluate_strategy(client, model, documents, questions,
                      query_vectors, strategy):

    chunks = []


    for document in documents:
        if strategy == "baseline":
            chunks.extend(chunk_document(document))

        elif strategy == "sentence_aware":
            chunks.extend(chunk_document_sentence_aware(
                clean_document(document),
                model.tokenizer,
                max_tokens=model.max_seq_length,
                overlap=32
            ))

        else:
            cleaned = clean_document(document)

            if strategy == "without_covers":
                cleaned = remove_cover_page(cleaned)

            chunks.extend(chunk_document_token_aware(
                cleaned,
                model.tokenizer,
                max_tokens=model.max_seq_length,
                overlap=32
            ))


    print(f"\n{strategy}: generating embeddings for {len(chunks)} chunks")

    embeddings = generate_embeddings(chunks, model)

    #Use a separate collection so we don't modify our actual data
    collection = f"marp_eval_{strategy}_{uuid.uuid4().hex}"

    client.create_collection(
        collection_name=collection,
        vectors_config=models.VectorParams(
            size=len(embeddings[0]),
            distance=models.Distance.COSINE
        )
    )

    try:
        #storing the chunks in batches to avoid large requests
        for start in range(0, len(chunks), 100):
            points = [
                models.PointStruct(
                    id=i,
                    vector=embeddings[i],
                    payload=chunks[i]
                )
                for i in range(start, min(start + 100, len(chunks)))
            ]

            client.upsert(
                collection_name=collection,
                points=points,
                wait=True
            )

        assert client.count(
            collection_name=collection,
            exact=True
        ).count == len(chunks)

        results = []

        for question, vector in zip(questions, query_vectors):

            hits = client.query_points(
                collection_name=collection,
                query=vector,
                limit=5,
                with_payload=True,
                search_params=models.SearchParams(exact=True)
            ).points

            found = 0
            groups = question["evidence_groups"]

            #check whether each expected fact is present in at least one of the retrieved chunks
            for group in groups:
                if any(
                    matches_evidence(hit.payload, evidence)
                    for hit in hits
                    for evidence in group["alternatives"]
                ):
                    found += 1

            passed = found == len(groups)

            print(
                f"{question['id']}: "
                f"{found}/{len(groups)} evidences found "
                f"- {'PASS' if passed else 'FAIL'}"
            )

            results.append({
                "id": question["id"],
                "split": question["split"],
                "question": question["question"],
                "evidence_found": found,
                "evidence_expected": len(groups),
                "passed": passed,
                "retrieved_chunks": [
                    hit.payload for hit in hits
                ]
            })

        return results

    finally:
        #cleaning up the temporary data even if evaluation fails
        client.delete_collection(collection_name=collection)

        print(f"Removed collection: {collection}")


def main():
    corpus_path = Path(sys.argv[1])
    catalogue_path = Path(sys.argv[2])
    output_path = Path(sys.argv[3])

    raw_corpus = corpus_path.read_bytes()
    documents = json.loads(raw_corpus)

    catalogue = json.loads(
        catalogue_path.read_text(encoding="utf-8-sig")
    )

    corpus_hash = hashlib.sha256(raw_corpus).hexdigest()

    #Just making sure both strategies use the original evaluation corpus
    if corpus_hash != catalogue["corpus_sha256"]:
        raise ValueError("Corpus does not match the test catalogue")

    #out-of-scope questions will be tested separately for fallback
    questions = [
        question for question in catalogue["questions"]
        if question["answerable"]
    ]

    model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")

    #generate the query embeddings once and reuse them
    # to keep the comparison consistent
    query_vectors = [
        model.encode(question["question"]).tolist()
        for question in questions
    ]

    client = QdrantClient(url="http://localhost:6333", timeout=60)

    results = {
        "corpus_sha256": corpus_hash,
        "catalogue_sha256": hashlib.sha256(
            catalogue_path.read_bytes()
        ).hexdigest(),
        "model": "all-MiniLM-L6-v2",
        "top_k": 5
    }

    try:
        for strategy in (
            "baseline",
            "improved",
            "without_covers",
            "sentence_aware"
        ):
            results[strategy] = evaluate_strategy(
                client, model, documents, questions,
                query_vectors, strategy
            )
    finally:
        client.close()

    print("\n--- RETRIEVAL EVALUATION ---")

    for strategy in (
        "baseline",
        "improved",
        "without_covers",
        "sentence_aware"
    ):
        rows = results[strategy]
        passed = sum(row["passed"] for row in rows)

        percentage = passed / len(rows) * 100

        print(
            f"{strategy}: {passed}/{len(rows)} "
            f"questions passed ({percentage:.2f}%)"
        )

        evaluation = [
            row for row in rows
            if row["split"] == "evaluation"
        ]

        evaluation_passed = sum(
            row["passed"] for row in evaluation
        )

        print(
            f"Evaluation set: "
            f"{evaluation_passed}/{len(evaluation)} passed"
        )

    with output_path.open("x", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    print("Results saved to:", output_path.resolve())


if __name__ == "__main__":
    main()
