# Retrieval-Augmented Generation (RAG) Fundamentals

Retrieval-Augmented Generation, usually shortened to RAG, is a technique that combines a large language model with an external knowledge source. Instead of relying only on what the model memorised during training, a RAG system first retrieves relevant passages from a document collection and then asks the model to answer using those passages as context. This grounding reduces hallucinations because the model can quote verifiable text rather than guessing.

## The RAG pipeline

A typical pipeline has two phases. During the indexing phase, documents are loaded, cleaned and split into chunks. Each chunk is converted into an embedding vector and stored in a vector database together with metadata such as the file name and chunk position. During the query phase, the user's question is embedded with the same model, the most similar chunks are retrieved, and the chunks are inserted into the prompt before the language model generates the final answer.

## Chunking strategy

Chunk size is one of the most important tuning parameters. Chunks that are too small lose context and may split a single idea across two vectors. Chunks that are too large dilute the meaning, so the embedding becomes a blurry average of many topics and retrieval precision falls. A common starting point is around 500 tokens per chunk with an overlap of 50 tokens, which keeps sentences that straddle a boundary available in both neighbouring chunks. Splitting on sentence or paragraph boundaries where possible produces passages that are easier for the model to read.

## Retrieval quality metrics

Retrieval is evaluated separately from generation. Precision at k measures the fraction of the top k retrieved chunks that are actually relevant. Recall at k measures how many of all the relevant chunks were found. Hit rate records whether at least one relevant chunk appears in the top k results. Mean Reciprocal Rank, abbreviated MRR, averages the inverse of the rank of the first relevant result, so it rewards systems that place the right passage at the very top. A good test set contains dozens of realistic questions, each labelled with the passage that contains the answer.

## Reranking and context windows

A first-stage retriever is fast but approximate. Many systems add a reranker, often a cross-encoder, which reads the query and each candidate together and produces a more accurate relevance score. Reranking is slower, so it is applied only to the top twenty or so candidates. Regardless of the retriever, the number of chunks placed in the prompt is limited by the model's context window, and stuffing in too many weak passages can distract the model, a failure sometimes called context pollution.

## Citations and failure modes

Good RAG answers cite their sources so users can verify claims. Typical failure modes include retrieving the wrong passage, retrieving the right passage but ignoring it during generation, and answering confidently when no relevant document exists. A relevance threshold helps with the last problem: if no chunk is similar enough to the query, the system should admit that the documents do not contain the answer instead of forcing an irrelevant excerpt into the prompt.
