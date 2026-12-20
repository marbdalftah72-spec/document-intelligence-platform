"""Core domain models."""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import uuid
from .utils import content_hash, word_count

def now_iso(): return datetime.now(timezone.utc).isoformat()
def new_id(prefix="doc"): return f"{prefix}_{uuid.uuid4().hex[:16]}"

CATEGORIES = ("invoice","contract","resume","report","email","policy","research","proposal","memo","other")
STATUSES = ("ingested","processing","processed","in_review","approved","rejected","archived","failed")

@dataclass
class Page:
    number: int
    text: str
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(number=int(d["number"]), text=d.get("text",""))

@dataclass
class Entity:
    text: str; label: str; start: int = -1; end: int = -1; confidence: float = 0.8
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**{k:d[k] for k in ("text","label","start","end","confidence") if k in d})

@dataclass
class Classification:
    category: str = "other"; confidence: float = 0.0; scores: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d):
        d = d or {}; return cls(d.get("category","other"), float(d.get("confidence",0)), dict(d.get("scores",{})))

@dataclass
class Document:
    title: str
    text: str
    id: str = field(default_factory=lambda: new_id("doc"))
    source: str = "inline"
    format: str = "txt"
    language: str = "en"
    status: str = "ingested"
    category: str = "other"
    tags: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    pages: list = field(default_factory=list)
    entities: list = field(default_factory=list)
    fields: dict = field(default_factory=dict)
    keywords: list = field(default_factory=list)
    summary: str = ""
    classification: dict = field(default_factory=dict)
    quality_score: float = 0.0
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    @property
    def word_count(self): return word_count(self.text)
    @property
    def char_count(self): return len(self.text or "")
    @property
    def hash(self): return content_hash(self.text)
    def touch(self): self.updated_at = now_iso()
    def add_tag(self, tag):
        tag = tag.strip().lower()
        if tag and tag not in self.tags: self.tags.append(tag); self.touch()
        return self
    def remove_tag(self, tag):
        if tag.lower() in self.tags: self.tags.remove(tag.lower()); self.touch()
        return self
    def to_dict(self, include_text=True):
        d = asdict(self)
        d["word_count"] = self.word_count; d["char_count"] = self.char_count; d["hash"] = self.hash
        if not include_text: d.pop("text", None)
        return d
    @classmethod
    def from_dict(cls, d):
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in dict(d).items() if k in known})

@dataclass
class WorkflowTask:
    title: str
    document_id: str
    id: str = field(default_factory=lambda: new_id("task"))
    assignee: str = ""
    status: str = "open"
    priority: str = "normal"
    due_at: str = ""
    notes: list = field(default_factory=list)
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d):
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in dict(d).items() if k in known})

@dataclass
class SearchHit:
    document_id: str; title: str; score: float; snippet: str = ""; category: str = "other"
    def to_dict(self): return asdict(self)
