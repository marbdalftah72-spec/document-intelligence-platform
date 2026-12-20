"""Platform configuration."""
from dataclasses import dataclass, field, asdict
from .errors import ConfigurationError

@dataclass
class PlatformConfig:
    name: str = "Document Intelligence Platform"
    max_document_chars: int = 2_000_000
    max_title_chars: int = 300
    summary_sentences: int = 3
    keyword_limit: int = 12
    search_limit: int = 20
    chunk_size: int = 1200
    chunk_overlap: int = 120
    retention_days: int = 365
    supported_formats: tuple = ("txt", "md", "json", "csv", "log")
    enable_redaction: bool = True
    default_language: str = "en"
    tags: list = field(default_factory=list)

    def validate(self):
        if not self.name.strip(): raise ConfigurationError("name must not be empty")
        for f in ("max_document_chars","max_title_chars","summary_sentences","keyword_limit","search_limit","chunk_size","retention_days"):
            if getattr(self, f) <= 0: raise ConfigurationError(f"{f} must be positive")
        if self.chunk_overlap < 0 or self.chunk_overlap >= self.chunk_size:
            raise ConfigurationError("chunk_overlap must be in [0, chunk_size)")
        if not self.supported_formats: raise ConfigurationError("supported_formats must not be empty")
        return self
    def to_dict(self):
        d = asdict(self); d["supported_formats"] = list(self.supported_formats); return d
    @classmethod
    def from_dict(cls, data):
        data = dict(data or {})
        if "supported_formats" in data: data["supported_formats"] = tuple(data["supported_formats"])
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known}).validate()
