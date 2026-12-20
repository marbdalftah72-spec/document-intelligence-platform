"""Lightweight named-entity recognition heuristics."""
import re
from .extraction import extract_dates, extract_amounts, extract_emails, extract_urls
from .models import Entity

ORG_SUFFIX = r"(?:Inc|LLC|Ltd|Corp|Corporation|Company|University|Institute|Foundation|Bank|Group|Labs|Systems|Technologies)"
ORG_RE = re.compile(r"\b([A-Z][A-Za-z&.-]+(?:\s+[A-Z][A-Za-z&.-]+){0,4}\s+" + ORG_SUFFIX + r")\b")
PERSON_RE = re.compile(r"\b([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b")
PLACE_HINTS = ("City","Town","Street","Road","Avenue","River","Mount","Lake","Island","Airport","Station")
COMMON_NON_PERSON = {"New York","United States","Dear Team","Best Regards","Kind Regards","Executive Summary"}

def _add(entities, seen, text, label, confidence, source):
    key = (text.lower(), label)
    if key in seen or len(text) < 2: return
    seen.add(key)
    idx = source.find(text)
    entities.append(Entity(text=text, label=label, start=idx, end=idx+len(text) if idx >= 0 else -1, confidence=confidence))

def extract_entities(text):
    text = text or ""; entities, seen = [], set()
    for v in extract_emails(text): _add(entities, seen, v, "EMAIL", 0.99, text)
    for v in extract_urls(text): _add(entities, seen, v, "URL", 0.99, text)
    for v in extract_dates(text): _add(entities, seen, v, "DATE", 0.95, text)
    for v in extract_amounts(text): _add(entities, seen, v, "MONEY", 0.93, text)
    org_spans = []
    for m in ORG_RE.finditer(text):
        org_spans.append(m.span()); _add(entities, seen, m.group(1), "ORGANIZATION", 0.85, text)
    for m in PERSON_RE.finditer(text):
        name = m.group(1)
        if name in COMMON_NON_PERSON: continue
        if any(s <= m.start() < e for s, e in org_spans): continue
        if any(name.endswith(" " + h) for h in PLACE_HINTS):
            _add(entities, seen, name, "LOCATION", 0.7, text)
        else:
            _add(entities, seen, name, "PERSON", 0.62, text)
    return sorted(entities, key=lambda e: (e.start < 0, e.start, e.label))

def entities_by_label(entities):
    out = {}
    for e in entities:
        d = e.to_dict() if hasattr(e, "to_dict") else dict(e)
        out.setdefault(d["label"], []).append(d["text"])
    return out

def extract_document_entities(doc):
    doc.entities = [e.to_dict() for e in extract_entities(doc.text)]
    return doc.entities
