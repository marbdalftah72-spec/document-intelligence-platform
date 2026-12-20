"""Text and general utilities (stdlib only)."""
import hashlib, re, unicodedata
from collections import Counter

STOPWORDS = frozenset("""a an and are as at be by for from has have in is it its of on or that the to was were will with this these those i you he she we they our your their not but if then than so such into over under between""".split())
_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")

def normalize_whitespace(text):
    return re.sub(r"\s+", " ", text or "").strip()

def normalize_unicode(text):
    return unicodedata.normalize("NFKC", text or "")

def slugify(text, max_length=80):
    s = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return (s[:max_length].strip("-") or "document")

def tokenize(text, remove_stopwords=False, min_length=1):
    toks = [t.lower().strip("'-") for t in _WORD.findall(text or "")]
    toks = [t for t in toks if len(t) >= min_length]
    if remove_stopwords:
        toks = [t for t in toks if t not in STOPWORDS]
    return toks

def word_count(text): return len(tokenize(text))
def sentence_split(text):
    text = normalize_whitespace(text)
    if not text: return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", text)
    return [p.strip() for p in parts if p.strip()]
def paragraph_split(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
def reading_time_minutes(text, wpm=200):
    if wpm <= 0: raise ValueError("wpm must be positive")
    return round(word_count(text) / wpm, 3)
def content_hash(text): return hashlib.sha256((text or "").encode("utf-8")).hexdigest()
def short_id(prefix, text, length=12):
    return f"{prefix}_{content_hash(text)[:length]}"
def term_frequencies(text, remove_stopwords=True):
    return Counter(tokenize(text, remove_stopwords=remove_stopwords, min_length=2))
def top_terms(text, limit=10):
    return term_frequencies(text).most_common(limit)
def chunk_text(text, size=1000, overlap=100):
    if size <= 0: raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size: raise ValueError("overlap must be in [0,size)")
    text = text or ""
    if len(text) <= size: return [text] if text else []
    out, start = [], 0
    while start < len(text):
        out.append(text[start:start+size]); start += size - overlap
    return out
def truncate(text, limit=200, suffix="..."):
    text = text or ""
    return text if len(text) <= limit else text[:max(0, limit-len(suffix))].rstrip() + suffix
def clamp(value, low, high): return max(low, min(high, value))
def percentage(part, whole):
    return round(100.0 * part / whole, 2) if whole else 0.0
def jaccard(a, b):
    a, b = set(a), set(b)
    return round(len(a & b) / len(a | b), 4) if (a | b) else 1.0
def cosine_similarity(text_a, text_b):
    ca, cb = term_frequencies(text_a), term_frequencies(text_b)
    if not ca or not cb: return 0.0
    dot = sum(ca[t] * cb[t] for t in ca.keys() & cb.keys())
    na = sum(v*v for v in ca.values()) ** 0.5
    nb = sum(v*v for v in cb.values()) ** 0.5
    return round(dot / (na * nb), 4) if na and nb else 0.0
