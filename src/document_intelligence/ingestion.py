"""Ingestion of text-like documents from strings, files, JSON and CSV."""
import csv, io, json, os
from .errors import UnsupportedFormatError, ValidationError
from .models import Document
from .preprocessing import clean_text, detect_language_hint, split_pages, strip_markdown
from .validation import validate_title, validate_text, validate_tags, validate_metadata, quality_score

SUPPORTED = {"txt","md","markdown","json","csv","log","text"}

def detect_format(filename="", content_type=""):
    ext = os.path.splitext(filename or "")[1].lstrip(".").lower()
    if ext: return "md" if ext == "markdown" else ext
    ct = (content_type or "").lower()
    if "json" in ct: return "json"
    if "csv" in ct: return "csv"
    if "markdown" in ct: return "md"
    return "txt"

def _title_from_text(text, fallback="Untitled Document"):
    for line in (text or "").splitlines():
        line = line.strip().lstrip("#").strip()
        if line: return line[:160]
    return fallback

def ingest_text(text, title=None, source="inline", fmt="txt", tags=None, metadata=None, config=None):
    fmt = (fmt or "txt").lower()
    if fmt not in SUPPORTED: raise UnsupportedFormatError(f"unsupported format: {fmt}")
    raw = text or ""
    if fmt == "json": raw, title = _from_json(raw, title)
    elif fmt == "csv": raw, title = _from_csv(raw, title)
    elif fmt in ("md","markdown"): raw = strip_markdown(raw) if title else raw
    cleaned = clean_text(raw)
    title = validate_title(title or _title_from_text(cleaned), config)
    validate_text(cleaned, config)
    doc = Document(title=title, text=cleaned, source=source, format=fmt,
                   language=detect_language_hint(cleaned),
                   tags=validate_tags(tags), metadata=validate_metadata(metadata))
    doc.pages = split_pages(cleaned)
    doc.quality_score = quality_score(cleaned)
    return doc

def _from_json(raw, title):
    try: data = json.loads(raw)
    except json.JSONDecodeError as e: raise ValidationError(f"invalid JSON document: {e}", "text")
    if isinstance(data, dict):
        title = title or data.get("title") or data.get("name")
        body = data.get("text") or data.get("body") or data.get("content")
        if body: return str(body), title
        lines = [f"{k}: {v}" for k, v in data.items()]
        return "\n".join(lines), title
    if isinstance(data, list):
        return "\n".join(json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x for x in data), title
    return str(data), title

def _from_csv(raw, title):
    rows = list(csv.reader(io.StringIO(raw or "")))
    if not rows: raise ValidationError("CSV document is empty", "text")
    header, body = rows[0], rows[1:]
    lines = []
    for row in body:
        pairs = [f"{header[i]}: {row[i]}" for i in range(min(len(header), len(row)))]
        lines.append("; ".join(pairs))
    return "\n".join(lines) or ", ".join(header), title or "CSV Document"

def ingest_file(path, title=None, tags=None, metadata=None, config=None):
    if not os.path.isfile(path): raise ValidationError(f"file not found: {path}", "path")
    fmt = detect_format(path)
    if fmt not in SUPPORTED: raise UnsupportedFormatError(f"unsupported format: {fmt}")
    with open(path, encoding="utf-8", errors="replace") as fh: raw = fh.read()
    meta = dict(metadata or {}); meta.setdefault("filename", os.path.basename(path))
    meta.setdefault("size_bytes", os.path.getsize(path))
    return ingest_text(raw, title=title, source=str(path), fmt=fmt, tags=tags, metadata=meta, config=config)

def ingest_batch(items, config=None):
    """Items: dicts with text/title/... Returns (documents, errors)."""
    docs, errors = [], []
    for i, item in enumerate(items or []):
        try:
            docs.append(ingest_text(item.get("text",""), title=item.get("title"),
                        source=item.get("source","batch"), fmt=item.get("format","txt"),
                        tags=item.get("tags"), metadata=item.get("metadata"), config=config))
        except Exception as e:  # per-item isolation is the point of batch ingest
            errors.append({"index": i, "error": str(e)})
    return docs, errors
