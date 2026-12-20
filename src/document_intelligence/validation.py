"""Validation helpers."""
import re
from .config import PlatformConfig
from .errors import ValidationError
from .models import CATEGORIES, STATUSES

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.I)

def require_non_empty(value, field):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"{field} must not be empty", field)
    return value
def validate_email(value):
    if not EMAIL_RE.match(value or ""): raise ValidationError("invalid email address", "email")
    return value.lower()
def validate_url(value):
    if not URL_RE.match(value or ""): raise ValidationError("invalid URL", "url")
    return value
def validate_title(title, config=None):
    config = config or PlatformConfig()
    require_non_empty(title, "title")
    if len(title) > config.max_title_chars: raise ValidationError("title is too long", "title")
    return title.strip()
def validate_text(text, config=None):
    config = config or PlatformConfig()
    require_non_empty(text, "text")
    if len(text) > config.max_document_chars: raise ValidationError("document text is too large", "text")
    return text
def validate_category(category):
    if category not in CATEGORIES: raise ValidationError(f"unknown category: {category}", "category")
    return category
def validate_status(status):
    if status not in STATUSES: raise ValidationError(f"unknown status: {status}", "status")
    return status
def validate_tags(tags):
    if tags is None: return []
    if not isinstance(tags, (list, tuple)): raise ValidationError("tags must be a list", "tags")
    out = []
    for t in tags:
        if not isinstance(t, str) or not t.strip(): raise ValidationError("each tag must be a non-empty string", "tags")
        v = t.strip().lower()
        if len(v) > 60: raise ValidationError("tag is too long", "tags")
        if v not in out: out.append(v)
    return out
def validate_metadata(metadata):
    if metadata is None: return {}
    if not isinstance(metadata, dict): raise ValidationError("metadata must be an object", "metadata")
    for k in metadata:
        if not isinstance(k, str) or not k.strip(): raise ValidationError("metadata keys must be strings", "metadata")
    return dict(metadata)
def validate_document_payload(data, config=None, partial=False):
    if not isinstance(data, dict): raise ValidationError("payload must be an object")
    out = {}
    if not partial or "title" in data: out["title"] = validate_title(data.get("title",""), config)
    if not partial or "text" in data: out["text"] = validate_text(data.get("text",""), config)
    if "tags" in data: out["tags"] = validate_tags(data.get("tags"))
    if "metadata" in data: out["metadata"] = validate_metadata(data.get("metadata"))
    if "category" in data: out["category"] = validate_category(data["category"])
    if "status" in data: out["status"] = validate_status(data["status"])
    for k in ("source","format","language"):
        if k in data:
            if not isinstance(data[k], str): raise ValidationError(f"{k} must be a string", k)
            out[k] = data[k].strip()
    return out
def quality_issues(text):
    issues = []
    if not (text or "").strip(): return ["empty text"]
    if len(text.strip()) < 40: issues.append("very short document")
    letters = sum(c.isalpha() for c in text)
    if letters / max(len(text),1) < 0.45: issues.append("low alphabetic ratio")
    if "\ufffd" in text: issues.append("contains replacement characters")
    if text.count("\n\n") == 0 and len(text) > 2000: issues.append("no paragraph breaks")
    return issues
def quality_score(text):
    issues = quality_issues(text)
    score = 1.0 - 0.18 * len(issues)
    if len((text or "").strip()) >= 500: score += 0.05
    return round(max(0.0, min(1.0, score)), 3)
