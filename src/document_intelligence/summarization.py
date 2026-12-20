"""Extractive summarization and keyword extraction."""
from collections import Counter
from .utils import sentence_split, tokenize, term_frequencies, truncate

def extract_keywords(text, limit=12):
    freq = term_frequencies(text)
    # Prefer terms that recur; singletons only fill remaining slots.
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [t for t, _ in ranked[:limit]]

def keyword_scores(text, limit=12):
    freq = term_frequencies(text); total = sum(freq.values()) or 1
    return [{"term": t, "count": c, "weight": round(c/total, 4)}
            for t, c in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]

def summarize(text, sentences=3):
    if sentences <= 0: raise ValueError("sentences must be positive")
    sents = sentence_split(text)
    if not sents: return ""
    if len(sents) <= sentences: return " ".join(sents)
    freq = term_frequencies(text)
    scored = []
    for i, sent in enumerate(sents):
        toks = tokenize(sent, remove_stopwords=True, min_length=2)
        score = sum(freq.get(t, 0) for t in toks) / max(len(toks), 1)
        if i == 0: score *= 1.25          # lead bias
        if 4 <= len(toks) <= 40: score *= 1.1
        scored.append((score, i, sent))
    chosen = sorted(sorted(scored, reverse=True)[:sentences], key=lambda x: x[1])
    return " ".join(s for _, _, s in chosen)

def bullet_summary(text, bullets=5):
    summary = summarize(text, sentences=bullets)
    return [f"- {s}" for s in sentence_split(summary)]

def title_suggestion(text, max_words=8):
    keywords = extract_keywords(text, limit=max_words)
    return " ".join(k.title() for k in keywords) or "Untitled Document"

def summarize_document(doc, sentences=3, keyword_limit=12):
    doc.summary = summarize(doc.text, sentences=sentences)
    doc.keywords = extract_keywords(doc.text, limit=keyword_limit)
    return doc.summary
