# BM25 and Hybrid Search

Search systems fall into two families. Lexical search matches the actual words of the query against the words in documents. Semantic search compares embeddings and can find passages that express the same idea with different vocabulary. Hybrid search combines both so that each covers the other's weaknesses.

## How BM25 works

BM25, short for Best Match 25, is the most widely used lexical ranking function and is the default in engines such as Lucene and Elasticsearch. For every query term it multiplies an inverse document frequency weight, which rewards rare words, by a saturating term frequency component. Seeing a word ten times is better than seeing it once, but the benefit flattens out. A length normalisation factor then penalises very long documents so they do not win simply because they contain more words.

## Parameters

The parameter k1 controls term frequency saturation and is typically set between 1.2 and 2.0. The parameter b controls how strongly document length is normalised: b equal to 0 disables normalisation and b equal to 1 applies it fully, with 0.75 being the common default. Before scoring, text is usually lowercased, split into tokens, stripped of stop words such as "the" and "of", and sometimes stemmed so that "embeddings" and "embedding" match.

## Strengths and weaknesses

BM25 excels at exact identifiers, error codes, product names and rare technical terms, because a dense model may blur such tokens. It fails when the question uses different words from the document, for example asking about "automobile" when the text says "car". Dense retrieval has the opposite profile: it handles paraphrases but can miss precise keywords.

## Reciprocal Rank Fusion

Scores from BM25 and cosine similarity live on different scales, so adding them directly is unreliable. Reciprocal Rank Fusion, or RRF, avoids the problem by using only ranks. Each retriever contributes 1 divided by the sum of a constant k and the rank of the document in its list, and the contributions are added. The constant k is usually 60, which dampens the influence of the very top ranks. Documents that appear near the top of both lists receive the highest fused score. Optional weights let one retriever count more than the other.

## Implementation notes

An inverted index maps each term to the documents containing it, so a query only touches the postings of its own terms and BM25 over thousands of chunks takes well under a millisecond. The index should be rebuilt or updated whenever documents are added or removed. A typical hybrid pipeline fetches about twenty candidates from each retriever, fuses them with RRF and keeps the top four or five for the prompt.
