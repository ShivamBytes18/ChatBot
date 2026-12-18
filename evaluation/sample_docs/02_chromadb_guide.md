# ChromaDB Guide

ChromaDB is an open-source vector database designed for AI applications. It stores embeddings together with their original documents and metadata, and it supports fast nearest-neighbour search. It can run in memory for experiments, as a persistent local database, or as a client talking to a remote server.

## Clients and persistence

The PersistentClient class stores all data in a directory on disk, such as ./chroma_db, so collections survive application restarts. The in-memory EphemeralClient loses everything when the process ends and is mainly used for unit tests. Under the hood, a persistent client keeps metadata in a SQLite file named chroma.sqlite3 and writes the vector index segments into sub-folders identified by UUIDs.

## Collections

A collection is a named group of records, similar to a table. Each record has a unique string id, an embedding, an optional document string and an optional metadata dictionary. The get_or_create_collection method returns an existing collection or creates a new one. Every embedding in a collection must have the same dimensionality, so a collection built with a 384-dimensional model cannot accept 768-dimensional vectors.

## Distance metrics

Chroma uses an HNSW index, which stands for Hierarchical Navigable Small World graph. The distance function is chosen when the collection is created through the hnsw:space setting. The options are l2 for squared Euclidean distance, which is the default, ip for inner product, and cosine for cosine distance. For normalised text embeddings cosine is the natural choice. Cosine distance equals one minus cosine similarity, so a distance of 0.2 corresponds to a similarity of 0.8.

## Metadata filtering

Queries can be restricted with a where filter on metadata. The filter supports comparison operators such as $eq, $ne, $gt and $lte, set operators such as $in and $nin, and logical operators $and and $or to combine conditions. For a multi-user application, every record should carry a user_id field and every query should filter on it so that one person can never retrieve another person's data. The where_document argument filters on the document text itself using $contains.

## Core operations

The add method inserts new records and raises an error on duplicate ids, whereas upsert inserts or overwrites. The query method takes one or more query embeddings and an n_results value and returns the ids, documents, metadatas and distances of the nearest neighbours. The get method fetches records by id or by metadata filter without performing a similarity search. The delete method removes records by id or filter, and count returns the number of records. If n_results is larger than the number of stored records, newer versions simply return fewer results.

## Tuning and scale

The HNSW parameters construction_ef and search_ef trade accuracy for speed: larger values give better recall but slower indexing or queries. For collections with fewer than a few hundred thousand vectors, the defaults are normally fast enough to answer in a few milliseconds. Chroma is single-node, so very large deployments may prefer a distributed alternative.
