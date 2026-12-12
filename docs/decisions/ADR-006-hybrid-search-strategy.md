STATUS: Proposed

CONTEXT:
The current Retrieval service relies exclusively on semantic similarity. 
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

RATIONALE:
Dense retrieval is useful for identifying semantic similarities, while
BM25 can help retrieve information containing specific terms, such as
regulation names and academic terminology.

In this case we chose to implement BM25 within Retrieval because the current corpus is relatively small and introducing another search engine would add deployment and data synchronisation complexity.

This approach also maintains the existing responsibilities of Indexing
and Retrieval established in ADR-005.

CONSEQUENCES:
Hybrid retrieval introduces additional processing during each search.
Retrieving and processing the indexed text for BM25 may become expensive
as the corpus grows.

The normalisation method and fusion weights must be evaluated to
determine whether the combined approach improves retrieval effectiveness
compared with dense retrieval alone.
