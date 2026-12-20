"""Corpus analytics and duplicate detection."""
from collections import Counter
from .compliance import compliance_report
from .utils import cosine_similarity, percentage, term_frequencies
from .validation import quality_issues

def _distribution(docs, attr):
    counts = Counter(getattr(d, attr) for d in docs)
    total = len(docs)
    return [{"value": k, "count": v, "percent": percentage(v, total)}
            for k, v in counts.most_common()]

def corpus_stats(docs):
    docs = list(docs)
    if not docs:
        return {"documents": 0, "total_words": 0, "total_chars": 0, "avg_words": 0,
                "avg_quality": 0, "by_category": [], "by_status": [], "by_format": [],
                "top_keywords": [], "top_tags": [], "sensitive_documents": 0}
    words = [d.word_count for d in docs]
    keywords, tags = Counter(), Counter()
    for d in docs:
        keywords.update(d.keywords); tags.update(d.tags)
    return {
        "documents": len(docs), "total_words": sum(words),
        "total_chars": sum(d.char_count for d in docs),
        "avg_words": round(sum(words) / len(docs), 2),
        "min_words": min(words), "max_words": max(words),
        "avg_quality": round(sum(d.quality_score for d in docs) / len(docs), 3),
        "by_category": _distribution(docs, "category"),
        "by_status": _distribution(docs, "status"),
        "by_format": _distribution(docs, "format"),
        "by_language": _distribution(docs, "language"),
        "top_keywords": [{"term": t, "count": c} for t, c in keywords.most_common(15)],
        "top_tags": [{"tag": t, "count": c} for t, c in tags.most_common(15)],
        "sensitive_documents": sum(1 for d in docs if not compliance_report(d)["clean"]),
        "documents_with_issues": sum(1 for d in docs if quality_issues(d.text)),
    }

def find_duplicates(docs, threshold=0.9):
    docs = list(docs); pairs = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            if docs[i].hash == docs[j].hash:
                pairs.append({"a": docs[i].id, "b": docs[j].id, "similarity": 1.0, "exact": True})
            else:
                sim = cosine_similarity(docs[i].text, docs[j].text)
                if sim >= threshold:
                    pairs.append({"a": docs[i].id, "b": docs[j].id, "similarity": sim, "exact": False})
    return sorted(pairs, key=lambda p: -p["similarity"])

def similar_documents(target, docs, limit=5):
    scored = []
    for d in docs:
        if d.id == target.id: continue
        scored.append({"document_id": d.id, "title": d.title,
                       "similarity": cosine_similarity(target.text, d.text)})
    return sorted(scored, key=lambda x: -x["similarity"])[:limit]

def vocabulary(docs, limit=50):
    counter = Counter()
    for d in docs: counter.update(term_frequencies(d.text))
    return [{"term": t, "count": c} for t, c in counter.most_common(limit)]
