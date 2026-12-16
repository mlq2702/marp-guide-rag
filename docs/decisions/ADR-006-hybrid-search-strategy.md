STATUS: Proposed

CONTEXT:
At the start of Sprint 2, the Retrieval service relied
exclusively on semantic similarity.
During the chunking experiments, we found that some relevant chunks
were not retrieved despite containing the information required to answer
the question.

ALTERNATIVES CONSIDERED:
We considered continuing with dense retrieval, implementing BM25
within the Retrieval service, or introducing a separate search engine
to support lexical retrieval.

DECISION:
We will combine dense retrieval with BM25 within the Retrieval service.

Dense retrieval will continue using the embeddings stored in Qdrant,
while BM25 will use the text of the same indexed chunks. The scores
from both methods will be normalised and combined using weighted fusion.

The existing communication contract between Chat and Retrieval will
remain unchanged.

Both retrieval methods return up to 20 candidates. Their scores
are normalised relative to their maximum positive score and
combined using equal weights of 0.5.

Candidates are deduplicated using their chunk identifiers before
returning the requested number of results.

RATIONALE:
Dense retrieval is useful for identifying semantic similarities, while
BM25 can help retrieve information containing specific terms, such as
regulation names and academic terminology.

In this case we chose to implement BM25 within Retrieval because the current corpus is relatively small and introducing another search engine would add deployment and data synchronisation complexity.

This approach also maintains the existing responsibilities of Indexing
and Retrieval established in ADR-005.

(After the experiments):

The comparative evaluation showed that lexical retrieval could
recover relevant evidence missed by dense retrieval. However,
it did not improve the overall retrieval success rate.

We retained Hybrid Search because both methods demonstrated
complementary behaviour, and kept equal fusion weights to avoid
overfitting against the existing evaluation catalogue.

CONSEQUENCES:
Hybrid retrieval introduces additional processing during each search.
Retrieving and processing the indexed text for BM25 may become expensive
as the corpus grows.

The normalisation method and fusion weights must be evaluated to
determine whether the combined approach improves retrieval effectiveness
compared with dense retrieval alone.

(After the experiments):

Hybrid Search introduces additional retrieval latency and
does not guarantee better results for every query.

The combined scores are relative to the retrieved candidates
and cannot independently establish whether sufficient evidence
exists to answer a question.
