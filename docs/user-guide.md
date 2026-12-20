# User Guide

## What this platform does

You give it documents (plain text, Markdown, JSON, CSV, logs). For each one
it automatically:

- detects the **category** (invoice, contract, report, proposal, memo, …)
  with a confidence score;
- extracts **structured fields** — emails, dates, amounts, references,
  key-value pairs, action items;
- recognizes **entities** — people, organizations, places, dates, money;
- writes an **extractive summary** and picks **keywords**;
- scores **quality** and flags **sensitive data** (emails, payment cards,
  IBANs, credential-looking strings) with one-click redaction;
- indexes everything for **ranked full-text search** with snippets.

Documents then move through a **review workflow**
(`processed → in_review → approved/rejected → archived`) with assignable
**tasks**, priorities and SLA due dates. Corpus-level **analytics** and
**reports** (Markdown/CSV/JSON/HTML) summarize the whole collection, and
**duplicate detection** finds exact and near-duplicate documents.

## Typical flow

```bash
PYTHONPATH=src python3 -m document_intelligence --db data.json ingest examples/quarterly-report.txt
PYTHONPATH=src python3 -m document_intelligence --db data.json ingest examples/invoice.txt
PYTHONPATH=src python3 -m document_intelligence --db data.json search "quarterly metrics"
PYTHONPATH=src python3 -m document_intelligence --db data.json report
```

## Review workflow (Python)

```python
from document_intelligence import DocumentIntelligenceAPI
from document_intelligence.persistence import JsonRepository

api = DocumentIntelligenceAPI(repository=JsonRepository("data.json"))
doc = api.create_document({"title": "Policy Update", "text": "..."})
api.transition_document(doc.id, "in_review", actor="reviewer")
task = api.create_task({"title": "Approve policy", "document_id": doc.id,
                        "assignee": "reviewer", "priority": "high"})
api.update_task(task.id, {"status": "done", "note": "Approved"})
api.transition_document(doc.id, "approved", actor="reviewer")
```

## Notes and limits

- Classification/extraction are transparent heuristics, not ML: they are
  fast, explainable and dependency-free, and their confidence scores tell
  you when to route a document to human review.
- Binary formats (PDF/DOCX) are out of scope for a stdlib-only build —
  extract text first, then ingest the text.
- The JSON repository suits small/medium corpora; swap in a database
  behind the same interface for larger deployments (see architecture.md).
