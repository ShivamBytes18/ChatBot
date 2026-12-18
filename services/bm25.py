"""A small, dependency-free BM25 (Okapi) index used for the lexical half of hybrid search."""
import math
import re
from collections import Counter, defaultdict

_WORD_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = frozenset(
    """a an the and or but if then else of to in on at by for with from into over under
    is are was were be been being am do does did done has have had having it its this that
    these those as not no so than too very can could should would will shall may might must
    i me my we our you your he she they them his her their what which who whom whose when where
    why how about also just only more most other some such there here up down out off again
    s t""".split()
)


def _stem(word: str) -> str:
    """Very light stemmer: plural -> singular, strip -ing/-ed/-ly, drop a trailing silent 'e'.

    Chosen so that e.g. embedding/embeddings, store/stores/storing, hash/hashes/hashing agree.
    """
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith(("sses", "shes", "ches", "xes", "zes")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for suffix in ("ingly", "edly", "ing", "ed", "ly"):
        if word.endswith(suffix) and len(word) > len(suffix) + 3:
            word = word[: -len(suffix)]
            break
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def tokenize(text: str):
    return [_stem(w) for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS]


class BM25Index:
    def __init__(self, ids, texts, k1: float = 1.5, b: float = 0.75):
        self.ids = list(ids)
        self.k1, self.b = k1, b
        self.doc_len = []
        self.postings = defaultdict(list)  # term -> [(doc_idx, term_freq)]
        for idx, text in enumerate(texts):
            tokens = tokenize(text)
            self.doc_len.append(len(tokens))
            for term, tf in Counter(tokens).items():
                self.postings[term].append((idx, tf))
        n = len(self.ids)
        self.avg_len = (sum(self.doc_len) / n) if n else 0.0
        self.idf = {
            term: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5))
            for term, p in self.postings.items()
        }

    def __len__(self):
        return len(self.ids)

    def search(self, query: str, top_n: int = 20):
        """Return [(doc_id, score)] sorted by descending BM25 score (score > 0 only)."""
        if not self.ids:
            return []
        scores = defaultdict(float)
        for term in set(tokenize(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for idx, tf in self.postings[term]:
                norm = 1 - self.b + self.b * (self.doc_len[idx] / (self.avg_len or 1.0))
                scores[idx] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
        return [(self.ids[i], s) for i, s in ranked]
