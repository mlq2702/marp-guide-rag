
# Chunking Evaluation

## Context

The original chunking strategy was based on a fixed number
of words rather than tokens. After evaluating the existing
implementation, I found that 235 out of 870 chunks (27.01%)
exceeded the embedding model's input limit of 256 tokens.

Different chunking strategies were therefore implemented
and evaluated to address this issue and investigate whether
retrieval effectiveness could also be improved.

## Evaluation approach

All strategies were evaluated using the same conditions:

- Corpus: 18 documents containing 353 pages.
- Embedding model: all-MiniLM-L6-v2.
- Retrieval method: cosine similarity.
- Number of retrieved chunks: 5.
- Catalogue: 13 answerable questions.

A question was considered successful when all its expected
evidence was present within the retrieved chunks.

Separate temporary Qdrant collections were used to avoid
interfering with the existing indexed documents.

## Results

| Strategy | Chunks | Passed | Evaluation subset |
|---|---:|---:|---:|
| Original word-based | 870 | 11/13 | 9/10 |
| Token-aware | 944 | 10/13 | 8/10 |
| Token-aware without covers | 928 | 10/13 | 8/10 |
| Sentence-aware | 981 | 11/13 | 8/10 |

Both the token-aware and sentence-aware strategies produced
no chunks exceeding the model's token limit.

During the evaluation, a valid alternative source for Q08
was retrieved but not recognised by the original catalogue.
The catalogue was updated and all strategies were evaluated
again using their previously retrieved results.

## Findings and decision

Although token-aware chunking prevented truncation, it did
not necessarily improve retrieval effectiveness.

Removing conventional cover pages did not improve the
results either.

Sentence-aware chunking recovered evidence that the original
strategy failed to retrieve for Q02. However, it failed to
retrieve the required evidence for Q12.

For now, sentence-aware chunking will be used in further
hybrid retrieval experiments due to its ability to respect
the token limit while attempting to preserve complete
sentences.

The final chunking strategy will be selected after comparing
its performance with the original strategy using Hybrid Search.

## Limitations

The catalogue is relatively small and some implementation
decisions were influenced by its results. An independent
evaluation will therefore be needed.

These experiments measure evidence retrieval rather than
the correctness of the generated answers.

## Related files

- [Chunking audit](../../scripts/audit_chunking.py)
- [Retrieval evaluation](../../scripts/evaluate_retrieval.py)
- [Original catalogue](../../tests/evaluation/test_catalogue.json)
- [Revised catalogue](../../tests/evaluation/test_catalogue_v2.json)
- [Token-aware chunking](../../services/indexing/token_chunking.py)
- [Sentence-aware chunking](../../services/indexing/sentence_chunking.py)

## Hybrid Search Evaluation

Following the initial chunking experiments, we compared the original word-based chunking strategy and the sentence-aware strategy using both dense and hybrid search.

The same corpus of 18 documents, embedding model and revised question catalogue were used across all four configurations. Hybrid Search retrieved up to 20 candidates from each retrieval strategy and combined their normalised scores using equal weights. The final result was limited to five chunks.

| Configuration | Answerable questions | Evaluation subset | Median retrieval latency |
|---|---:|---:|---:|
| Original + Dense | 11/13 | 9/10 | 19.24 ms |
| Original + Hybrid | 10/13 | 8/10 | 180.68 ms |
| Sentence-aware + Dense | 11/13 | 8/10 | 17.33 ms |
| Sentence-aware + Hybrid | 11/13 | 8/10 | 187.41 ms |

Hybrid Search did not improve the overall retrieval success rate compared to dense search. However, the results showed that both retrieval strategies can complement each other.

For Q12, Hybrid Search recovered the required evidence from page 6 of the Academic Integrity Regulations in first position, whereas sentence-aware dense search failed to retrieve it within the top five results.

On the other hand, introducing BM25 displaced the relevant evidence for Q06 and none of the configurations retrieved the required evidence for Q05.

### Latency Investigation

Initially, the median retrieval latency for sentence-aware Hybrid Search was 22,452.50 ms. Further investigation showed that requests to Qdrant through localhost consistently took approximately two seconds.

We compared five requests to each address and obtained median response times of 2,043.81 ms through localhost and 14.36 ms through 127.0.0.1.

After switching to the IPv4 loopback address, the evaluation produced the same question-level results, while the median latency of sentence-aware Hybrid Search decreased to 187.41 ms.

The two integration tests also decreased from 26.54 seconds to 2.07 seconds. Hence, no changes to the retrieval algorithms were required to address this issue.

### Final Decision

We selected sentence-aware chunking with conservative preprocessing and Hybrid Search using equal fusion weights.

Although the selected configuration did not improve overall retrieval success compared to the original dense search, it eliminated oversized chunks and demonstrated the complementary behaviour of semantic and lexical retrieval.

It was also decided to not optimize the fusion weights against the existing catalogue, as this could lead to overfitting.

### Migration and Implementation Verification

The selected chunking strategy was integrated into the Indexing pipeline. A new Qdrant collection, `marp_chunks_v2`, was introduced to prevent mixing chunks generated by different strategies.

The migration reused the existing extracted document versions and the actual Indexing pipeline.

| Metric | Original collection | New collection |
|---|---:|---:|
| Document versions | 18 | 18 |
| Chunks | 870 | 981 |
| Oversized chunks | 235 | 0 |

Also, the original collection was preserved for rollback purposes.

A subsequent verification of all 981 stored chunks confirmed that the maximum token count was 256 and that the document identifiers, content hashes, titles, URLs and page references were valid.

### Limitations

The existing catalogue was used to support implementation decisions and therefore does not represent a completely independent final evaluation.

The latency measurements are indicative rather than a formal performance benchmark. Query embedding generation and LLM response generation were excluded from the measurements.

The migration and retrieval verification do not constitute an end-to-end test of the deployed chatbot or an evaluation of its citation accuracy.

### Reproduction

The hybrid retrieval experiment can be executed using `scripts/evaluate_retrieval.py` with the `--hybrid` argument, the original evaluation corpus and `tests/evaluation/test_catalogue_v2.json`.

The isolated Qdrant instance defined in `docker-compose.test.yml` must be running on port 16333.

A summary of the measured results is available in [Hybrid Retrieval Results](../../tests/evaluation/hybrid-retrieval-summary.json).

### Related implementation commits

- `9605bdb` – Hybrid Search integration and Qdrant integration testing.
- `09042af` – Hybrid Search quality and latency evaluation.
- `4f37f12` – IPv4 loopback correction for integration testing.
- `8f6570b` – Sentence-aware chunking and versioned collection.
- `bb19cd4` – Document reindexing script.

## Retrieval Context Size

Following the previous experiments, we investigated whether
increasing the number of retrieved chunks could improve the
availability of relevant evidence for answer generation.

Using the existing Hybrid Search implementation and the
marp_chunks_v2 collection, we evaluated four different
retrieval limits without modifying the indexed documents.

| Retrieval limit | Answerable questions | Evaluation subset |
|---|---:|---:|
| Top 5 | 11/13 | 8/10 |
| Top 10 | 13/13 | 10/10 |
| Top 15 | 13/13 | 10/10 |
| Top 20 | 13/13 | 10/10 |

Increasing the retrieval limit to ten allowed us to recover
the missing evidence for Q05 and Q06. Further increases
provided no additional improvement on this catalogue.

Therefore, we selected Top 10 for the Chat service to
increase evidence availability while limiting unnecessary
context.

The default Retrieval API parameters remain unchanged.

Experimental results:
[Top K Evaluation](../../tests/evaluation/top-k-evaluation.json).