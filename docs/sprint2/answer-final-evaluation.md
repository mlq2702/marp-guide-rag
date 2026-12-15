
# Answer and Citation Evaluation

## Methodology

A separate catalogue of 15 questions was prepared using
the original MARP corpus of 18 documents and 353 pages.

The catalogue contains 12 answerable questions and three
questions that the corpus provides insufficient evidence.

Expected answers and source metadata were established
before querying the Chat servce. Evidence anchors were
verified against the original extracted pages.

The catalogue was committed before evaluation (b00dfba). 

The evaluation runner sends HTTP requests to Chat and
records the responses, citations, response times and
potential request failures.

Citation matching checks the document title, physical PDF
page number and URL against the expected evidence.

A separate manual review considers answer correctness
and whether the cited material supports the generated claims.

## Experimental Configuration

- Embedding model: all-MiniLM-L6-v2.
- Sentence-aware chunking: maximum 256 tokens.
- Token overlap: 32.
- Qdrant collection: marp_chunks_v2 (981 chunks).
- Dense and BM25 fusion weights: 0.5 each.
- LLM: nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free.

## Comparative Results

| Metric | Top 10 | Top 20 |
|---|---:|---:|
| Expected citation matching | 10/12 | 10/12 |
| Correct fallback responses | 3/3 | 3/3 |
| Successful HTTP requests | 15/15 | 15/15 |
| Mean response time | 5.23 s | 5.38 s |
| Median response time | 5.16 s | 4.32 s |
| Maximum response time | 9.76 s | 16.97 s |

Raw results:

- [Run 01 - Top 10](../../tests/evaluation/final-evaluation-run-01.json)
- [Run 02 - Top 20](../../tests/evaluation/final-evaluation-run-02.json)

## Failure Analysis

With Top 10, F02 incorrectly reported the Masters pass
mark as 40% instead of 50%, while F08 returned an
insufficient-evidence response to an answerable question.

Further retrieval inspection showed that the missing
evidence appeared at ranks 18 and 17 respectively.

Increasing the retrieval limit to 20 recovered this evidence.
F08 was answered correctly, and F02 provided the correct
pass mark but cited the previous academic year's regulations.

However, F05 introduced an incorrect source page, resulting
in no overall improvement in expected citation matching.

## Semantic Review

The Top 10 responses were also reviewed against the
original source material.

| ID | Answer correctness | Observation |
|---|---|---|
| F01 | Partial | Some conditions omitted |
| F02 | Fail | Incorrect pass mark |
| F03 | Pass | Correct answer and source |
| F04 | Pass | Correct answer and source |
| F05 | Pass | Additional weakly relevant citation |
| F06 | Partial | Regulatory qualification omitted |
| F07 | Pass | Additional citation from a different study stage |
| F08 | Fail | Incorrect abstention |
| F09 | Pass | Correct answer and source |
| F10 | Pass | Additional citation concerning appeal procedures |
| F11 | Pass | Correct answer and source |
| F12 | Pass | Imprecise citation placement |
| F13-F15 | Pass | Correct insufficient-evidence responses |

These findings demonstrate that matching expected citation
metadata does not guarantee semantic correctness.

## Query Decomposition Experiment

The two unsuccessful Top 10 questions were manually
decomposed into two simpler queries each.

Five chunks were retrieved for each subquery and duplicate
chunks were removed.

| Question | Original Top 10 anchors | Decomposed anchors | Unique chunks |
|---|---:|---:|---:|
| F02 | 2/3 | 3/3 | 10 |
| F08 | 2/3 | 3/3 | 9 |

Both questions recovered all expected evidence without
exceeding ten unique chunks. However, this experiment used manually formulated subqueries for known failures. Automatic query decomposition was not implemented or evaluated on unseen questions.

This just stays as a possible future improvement.

## Final Decision

Top 10 was retained because increasing the context to 20
did not improve overall expected citation matching and
required twice as many retrieved chunks per LLM request.

Query decomposition remains a potential future improvement.

## Limitations

The initial evaluation contains only 12 answerable questions.
Each unsuccessful question therefore reduces the matching
percentage by approximately 8.33 percentage points.

The measured results should not be interpreted as a precise
estimate of performance across all possible MARP questions.

Only one execution was performed for each retrieval limit.
LLM variability and external provider latency may have
influenced the comparative results.

These experiments were conducted before Authentication and
Frontend were integrated into the system.

The evaluation script (`scripts/evaluate_chat.py`) was
subsequently adapted to authenticate before sending questions
and log out after completing the evaluation.

The original evaluation results remain unchanged.

Full system integration was verified separately, as documented
in [End-to-End Testing](end-to-end-testing.md).