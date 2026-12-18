# Text Embeddings and the BGE Models

An embedding is a dense list of floating point numbers that represents the meaning of a piece of text. Sentences with similar meaning end up close together in the vector space, even if they share no words. This property makes embeddings the foundation of semantic search, recommendation and clustering.

## Dimensions and model sizes

The BAAI General Embedding family, called BGE, offers several sizes. The bge-small-en-v1.5 model produces 384-dimensional vectors, bge-base-en-v1.5 produces 768 dimensions and bge-large-en-v1.5 produces 1024 dimensions. Larger models usually score higher on retrieval benchmarks but need more memory and compute. The small model has roughly 33 million parameters, which makes it a good fit for laptops and CPU-only servers.

## Maximum sequence length

BGE models accept at most 512 tokens per input. Anything longer is silently truncated, so the tail of an over-long passage never influences its embedding. This is the main reason document chunks are kept below that limit, for example 500 tokens, rather than embedding entire pages.

## Similarity measures

Cosine similarity compares the angle between two vectors and ignores their length. Because BGE outputs are normalised to unit length, cosine similarity equals the dot product, which is cheap to compute. Scores for related texts commonly fall between 0.6 and 0.9, while unrelated texts still tend to score around 0.3 to 0.5, so a similarity threshold needs to be tuned on real data rather than assumed.

## Query instructions

For short-query retrieval the BGE authors describe an optional instruction prefix, "Represent this sentence for searching relevant passages:", which is prepended to the query but not to the documents. Version 1.5 of the models was improved so that retrieval works acceptably without the instruction, which keeps pipelines simpler.

## FastEmbed

FastEmbed is a lightweight Python library from Qdrant that runs embedding models through ONNX Runtime instead of PyTorch. It avoids heavy GPU dependencies, downloads quantised model files on first use and caches them locally. Embedding a short query on a modern CPU usually takes only a few tens of milliseconds. The library returns a generator of NumPy arrays, which can be converted into plain lists before being stored in a vector database.

## Practical tips

Always embed documents and queries with the same model, because vectors from different models are not comparable. Cache the embeddings of repeated queries to save latency. Batch many chunks into one call when indexing, since batching amortises the fixed cost of each ONNX Runtime invocation. If you change the embedding model, you must re-embed the entire collection.
