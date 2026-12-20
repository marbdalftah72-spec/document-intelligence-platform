"""End-to-end processing pipeline."""
from .classification import classify_document
from .compliance import compliance_report
from .config import PlatformConfig
from .entities import extract_document_entities
from .extraction import extract_document_fields
from .ingestion import ingest_text, ingest_file
from .preprocessing import structure
from .summarization import summarize_document
from .validation import quality_issues, quality_score
from .workflow import transition

class Pipeline:
    """Ingest -> classify -> extract -> entities -> summarize -> validate."""
    def __init__(self, config=None):
        self.config = (config or PlatformConfig()).validate()
    def process(self, doc):
        if doc.status == "ingested":
            transition(doc, "processing", actor="pipeline")
        classify_document(doc)
        extract_document_fields(doc)
        extract_document_entities(doc)
        summarize_document(doc, sentences=self.config.summary_sentences,
                           keyword_limit=self.config.keyword_limit)
        doc.quality_score = quality_score(doc.text)
        doc.metadata["structure"] = structure(doc.text)
        doc.metadata["quality_issues"] = quality_issues(doc.text)
        doc.metadata["compliance"] = compliance_report(doc)
        if doc.status == "processing":
            transition(doc, "processed", actor="pipeline")
        doc.touch()
        return doc
    def process_text(self, text, title=None, **kwargs):
        if "format" in kwargs: kwargs["fmt"] = kwargs.pop("format")
        # Category/status are applied by the pipeline/workflow, not ingestion.
        kwargs.pop("category", None); kwargs.pop("status", None)
        return self.process(ingest_text(text, title=title, config=self.config, **kwargs))
    def process_file(self, path, **kwargs):
        return self.process(ingest_file(path, config=self.config, **kwargs))
    def process_batch(self, items):
        docs, errors = [], []
        for i, item in enumerate(items or []):
            try:
                docs.append(self.process_text(item.get("text",""), title=item.get("title"),
                            source=item.get("source","batch"), fmt=item.get("format","txt"),
                            tags=item.get("tags"), metadata=item.get("metadata")))
            except Exception as e:
                errors.append({"index": i, "error": str(e)})
        return {"documents": docs, "errors": errors,
                "processed": len(docs), "failed": len(errors)}
