# Document Intelligence Platform

A runnable document-understanding platform written in **pure Python
(standard library only)** — no third-party dependencies, no network calls,
no external services. It ingests text-like documents and turns them into
structured, searchable, reviewable knowledge.

## Subsystems

| Subsystem | Module | What it does |
|---|---|---|
| Ingestion | `ingestion` | Text, Markdown, JSON, CSV and log files; format detection; paging |
| Preprocessing | `preprocessing` | Cleaning, Markdown stripping, headings, structure, language hint |
| Classification | `classification` | Transparent keyword scoring into 10 categories with confidence |
| Extraction | `extraction` | Emails, URLs, dates, amounts, percentages, references, key-values, action items |
| Entities | `entities` | Person / organization / location / date / money / email / URL heuristics |
| Summarization | `summarization` | Extractive summary, keywords, bullet summary, title suggestion |
| Search | `search` | Inverted index, TF-IDF-style ranking, phrase bonus, filters, snippets |
| Workflow | `workflow` | Document state machine, review tasks, priorities, SLA due dates |
| Compliance | `compliance` | Sensitive-data detection (incl. Luhn-checked cards), redaction, retention |
| Analytics | `analytics` | Corpus statistics, distributions, duplicate & similarity detection |
| Reporting | `reporting` | Markdown document/corpus reports, CSV / JSON / HTML export |
| Templates | `templates` | Safe `{{placeholder}}` templates (memo, report, invoice, letter, proposal) |
| Persistence | `persistence` | Atomic JSON repository for documents and tasks |
| Pipeline | `pipeline` | End-to-end: ingest → classify → extract → entities → summarize → validate |
| API | `api` | In-process service, `(method, path, body)` router, stdlib WSGI app |
| CLI | `cli` | `demo`, `ingest`, `analyze`, `classify`, `extract`, `summarize`, `search`, `list`, `stats`, `report`, `export-csv`, `show`, `templates`, `serve` |
| Validation | `validation` | Payload validation, quality scoring and issue detection |
| Config / Models / Utils / Errors | `config`, `models`, `utils`, `errors` | Typed configuration, dataclasses, text utilities, typed errors |

## Quick start

```bash
cd project22-document-intelligence-platform
PYTHONPATH=src python3 -m document_intelligence demo
```

Ingest a file into a persistent JSON store, then search and report:

```bash
PYTHONPATH=src python3 -m document_intelligence --db data.json ingest examples/quarterly-report.txt
PYTHONPATH=src python3 -m document_intelligence --db data.json search "quarterly revenue"
PYTHONPATH=src python3 -m document_intelligence --db data.json report
PYTHONPATH=src python3 -m document_intelligence --db data.json stats
```

One-off analysis without storage:

```bash
PYTHONPATH=src python3 -m document_intelligence classify "Invoice INV-9 amount due total payment tax"
PYTHONPATH=src python3 -m document_intelligence extract "Contact ops@example.com by 2026-01-15, total $500.00"
PYTHONPATH=src python3 -m document_intelligence summarize "Long text here. More sentences follow. ..."
```

Serve the HTTP API (stdlib `wsgiref`):

```bash
PYTHONPATH=src python3 -m document_intelligence --db data.json serve --port 8765
# GET  /health            POST /documents        GET /documents
# GET  /documents/{id}    PATCH /documents/{id}  DELETE /documents/{id}
# GET  /documents/{id}/report   /redact   /similar
# POST /documents/{id}/transition
# GET|POST /search        GET /stats  /report  /duplicates  /export.csv  /export.json
# POST /tasks             GET /tasks            PATCH /tasks/{id}
# GET  /templates         POST /templates/render
```

## Python API

```python
from document_intelligence import DocumentIntelligenceAPI, Pipeline

api = DocumentIntelligenceAPI()
doc = api.create_document({
    "title": "Quarterly Operations Report",
    "text": "The quarterly report presents findings, analysis and metrics...",
    "tags": ["operations"],
})
print(doc.category, doc.keywords, doc.summary)
print(api.search("quarterly metrics"))
status, payload = api.handle("GET", "/stats")
```

Or process a single document without the store:

```python
doc = Pipeline().process_file("examples/invoice.txt")
print(doc.category, doc.fields["amounts"], doc.entities)
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Project layout

```
src/document_intelligence/   23 modules (see table above)
tests/                       unittest suite (50+ tests)
docs/                        architecture, API, CLI and user guides
examples/                    sample documents to ingest
```

## Design notes

- **Stdlib only** — runs anywhere Python 3.9+ runs; nothing to install.
- **Transparent intelligence** — classification/extraction rules are readable
  code with confidence scores, not a black box; swap in ML models behind the
  same interfaces when needed.
- **Validation** — payloads, config, workflow transitions and
  templates fail loudly with typed errors.
- **Atomic persistence** — the JSON repository writes via temp file + rename.

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Document Intelligence cover](https://capsule-render.vercel.app/api?type=waving&color=0:355c7d,50:6c5b7b,100:c06c84&height=160&section=header&text=Document%20Intelligence&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Document Intelligence repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=document-intelligence-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
