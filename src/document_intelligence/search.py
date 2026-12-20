"""Inverted-index full-text search with TF-IDF style ranking."""
import math, re
from collections import Counter, defaultdict
from .models import SearchHit
from .utils import tokenize, truncate

class SearchIndex:
    def __init__(self):
        self.documents = {}          # id -> Document
        self.postings = defaultdict(dict)  # term -> {doc_id: tf}
        self.doc_lengths = {}

    def __len__(self): return len(self.documents)
    def add(self, doc):
        if doc.id in self.documents: self.remove(doc.id)
        self.documents[doc.id] = doc
        tokens = tokenize(f"{doc.title} {doc.title} {' '.join(doc.tags)} {doc.text}",
                          remove_stopwords=True, min_length=2)
        counts = Counter(tokens)
        self.doc_lengths[doc.id] = max(len(tokens), 1)
        for term, tf in counts.items(): self.postings[term][doc.id] = tf
        return doc
    def add_many(self, docs):
        for d in docs: self.add(d)
        return len(docs)
    def remove(self, doc_id):
        doc = self.documents.pop(doc_id, None)
        if not doc: return False
        for term in list(self.postings):
            self.postings[term].pop(doc_id, None)
            if not self.postings[term]: del self.postings[term]
        self.doc_lengths.pop(doc_id, None)
        return True
    def clear(self):
        self.documents.clear(); self.postings.clear(); self.doc_lengths.clear()
    def _idf(self, term):
        df = len(self.postings.get(term, {}))
        return math.log((len(self.documents) + 1) / (df + 1)) + 1.0
    def _snippet(self, doc, terms, width=220):
        text = re.sub(r"\s+", " ", doc.text or "")
        low = text.lower(); pos = -1
        for t in terms:
            pos = low.find(t)
            if pos >= 0: break
        if pos < 0: return truncate(text, width)
        start = max(0, pos - 70)
        return ("..." if start else "") + truncate(text[start:start+width], width)
    def search(self, query, limit=20, category=None, tag=None, status=None):
        terms = tokenize(query or "", remove_stopwords=True, min_length=2)
        if not terms or limit <= 0: return []
        scores = Counter()
        for term in terms:
            idf = self._idf(term)
            for doc_id, tf in self.postings.get(term, {}).items():
                scores[doc_id] += (1 + math.log(tf)) * idf / math.sqrt(self.doc_lengths.get(doc_id, 1))
        hits = []
        for doc_id, score in scores.items():
            doc = self.documents[doc_id]
            if category and doc.category != category: continue
            if tag and tag.lower() not in doc.tags: continue
            if status and doc.status != status: continue
            # Exact phrase bonus.
            if query.strip().lower() in (doc.title + " " + doc.text).lower(): score *= 1.5
            hits.append(SearchHit(doc.id, doc.title, round(score, 4),
                                  self._snippet(doc, terms), doc.category))
        return sorted(hits, key=lambda h: -h.score)[:limit]
    def suggest_terms(self, prefix, limit=10):
        prefix = (prefix or "").lower()
        matches = [(len(v), t) for t, v in self.postings.items() if t.startswith(prefix)]
        return [t for _, t in sorted(matches, reverse=True)[:limit]]
    def stats(self):
        return {"documents": len(self.documents), "terms": len(self.postings),
                "postings": sum(len(v) for v in self.postings.values())}
