"""Structured field extraction with regular expressions."""
import re
from .preprocessing import extract_headings

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>\"')]+")
DATE_RE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b", re.I)
MONEY_RE = re.compile(r"(?:[$€£]\s?\d[\d,]*(?:\.\d{2})?|\b\d[\d,]*(?:\.\d{2})?\s?(?:USD|EUR|GBP|EGP)\b)")
PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?%")
REF_RE = re.compile(r"\b(?:INV|REF|PO|ORD|CASE|TICKET)[-\s]?[A-Z0-9]{3,}\b", re.I)
KV_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 _-]{1,40})\s*:\s*(.+?)\s*$", re.M)

def _unique(values):
    seen, out = set(), []
    for v in values:
        k = v.lower() if isinstance(v, str) else v
        if k not in seen: seen.add(k); out.append(v)
    return out

def extract_emails(text): return _unique([e.lower() for e in EMAIL_RE.findall(text or "")])
def extract_urls(text): return _unique([u.rstrip(".,;") for u in URL_RE.findall(text or "")])
def extract_dates(text): return _unique(DATE_RE.findall(text or ""))
def extract_amounts(text): return _unique([a.replace(" ", "") for a in MONEY_RE.findall(text or "")])
def extract_percentages(text): return _unique(PERCENT_RE.findall(text or ""))
def extract_references(text): return _unique([r.upper().replace(" ", "-") for r in REF_RE.findall(text or "")])

def extract_key_values(text):
    out = {}
    for key, value in KV_RE.findall(text or ""):
        k = re.sub(r"\s+", "_", key.strip().lower())
        if k not in ("http","https") and len(value) <= 300: out.setdefault(k, value.strip())
    return out

def extract_action_items(text):
    items = []
    for line in (text or "").splitlines():
        s = line.strip()
        m = re.match(r"^(?:[-*]\s*)?(?:\[\s*\]\s*)?(?:TODO|Action|Task)\s*[:\-]\s*(.+)$", s, re.I)
        if m: items.append(m.group(1).strip())
        elif re.match(r"^[-*]\s*\[\s*\]\s+", s):
            items.append(re.sub(r"^[-*]\s*\[\s*\]\s+", "", s).strip())
    return _unique(items)

def extract_fields(text):
    return {
        "emails": extract_emails(text), "urls": extract_urls(text),
        "dates": extract_dates(text), "amounts": extract_amounts(text),
        "percentages": extract_percentages(text), "references": extract_references(text),
        "key_values": extract_key_values(text), "action_items": extract_action_items(text),
        "headings": extract_headings(text),
    }

def extract_document_fields(doc):
    doc.fields = extract_fields(doc.text)
    return doc.fields
