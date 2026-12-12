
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

- [Chunking audit](../scripts/audit_chunking.py)
- [Retrieval evaluation](../scripts/evaluate_retrieval.py)
- [Original catalogue](../tests/evaluation/test_catalogue.json)
- [Revised catalogue](../tests/evaluation/test_catalogue_v2.json)
- [Token-aware chunking](../services/indexing/token_chunking.py)
- [Sentence-aware chunking](../services/indexing/sentence_chunking.py)
