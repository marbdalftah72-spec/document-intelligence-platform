"""Text preprocessing: cleaning, language hints, structure."""
import re
from .utils import normalize_unicode, normalize_whitespace, sentence_split, paragraph_split, tokenize

def clean_text(text, collapse_blank_lines=True):
    text = normalize_unicode(text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(c for c in text if c == "\n" or c == "\t" or ord(c) >= 32)
    lines = [re.sub(r"[ \t]+", " ", ln).rstrip() for ln in text.split("\n")]
    text = "\n".join(lines)
    if collapse_blank_lines: text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def strip_markdown(text):
    text = re.sub(r"```.*?```", " ", text or "", flags=re.S)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.M)
    text = re.sub(r"(\*\*|__|\*|_)", "", text)
    return clean_text(text)

def detect_language_hint(text):
    """Very small heuristic hint, not a language identifier."""
    toks = set(tokenize(text))
    hints = {
        "en": {"the","and","of","to","in","is","for","with"},
        "es": {"el","la","de","que","en","los","del","una"},
        "fr": {"le","la","de","des","et","est","dans","pour"},
        "de": {"der","die","und","den","von","mit","ist","das"},
    }
    scores = {k: len(toks & v) for k, v in hints.items()}
    best = max(scores, key=scores.get) if scores else "en"
    return best if scores.get(best, 0) else "en"

def extract_headings(text):
    headings = []
    for line in (text or "").splitlines():
        m = re.match(r"^(#{1,6})\s+(.+)$", line.strip())
        if m: headings.append({"level": len(m.group(1)), "text": m.group(2).strip()})
        elif line.strip() and line.strip().isupper() and 3 <= len(line.strip()) <= 90:
            headings.append({"level": 2, "text": line.strip().title()})
    return headings

def structure(text):
    paras = paragraph_split(text); sents = sentence_split(text)
    return {
        "paragraphs": len(paras), "sentences": len(sents),
        "headings": extract_headings(text),
        "avg_sentence_words": round(sum(len(tokenize(s)) for s in sents) / len(sents), 2) if sents else 0,
        "avg_paragraph_words": round(sum(len(tokenize(p)) for p in paras) / len(paras), 2) if paras else 0,
    }

def split_pages(text, chars_per_page=3000):
    if chars_per_page <= 0: raise ValueError("chars_per_page must be positive")
    text = clean_text(text)
    if not text: return []
    # Prefer explicit form-feed page breaks when present.
    if "\f" in text:
        return [{"number": i+1, "text": p.strip()} for i, p in enumerate(text.split("\f")) if p.strip()]
    paras, pages, current = paragraph_split(text), [], ""
    for para in paras:
        if current and len(current) + len(para) + 2 > chars_per_page:
            pages.append(current); current = para
        else:
            current = f"{current}\n\n{para}" if current else para
        while len(current) > chars_per_page:
            pages.append(current[:chars_per_page]); current = current[chars_per_page:]
    if current: pages.append(current)
    return [{"number": i+1, "text": p} for i, p in enumerate(pages)]

def normalize_for_search(text):
    return normalize_whitespace(normalize_unicode(text).lower())
