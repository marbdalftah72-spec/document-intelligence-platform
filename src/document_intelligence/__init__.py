"""Document Intelligence Platform.

Ingestion, classification, extraction, entity recognition, summarization,
search, workflow, compliance, analytics, reporting and persistence for
text documents — Python standard library only.
"""
from .api import DocumentIntelligenceAPI, make_wsgi_app
from .config import PlatformConfig
from .models import Document, WorkflowTask, Entity, Classification, SearchHit
from .pipeline import Pipeline
from .search import SearchIndex
from .persistence import JsonRepository

__version__ = "1.0.0"
__all__ = ["DocumentIntelligenceAPI", "make_wsgi_app", "PlatformConfig", "Document",
           "WorkflowTask", "Entity", "Classification", "SearchHit", "Pipeline",
           "SearchIndex", "JsonRepository", "__version__"]
