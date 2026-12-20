# API Reference

Three ways to use the same service:

1. **Python objects** — `DocumentIntelligenceAPI` methods.
2. **Router** — `api.handle(method, path, body, query) -> (status, payload)`.
3. **HTTP** — `make_wsgi_app(api)` with any WSGI server, or
   `python -m document_intelligence serve`.

## Routes

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness + counts |
| POST | `/documents` | Create + process a document (`title`, `text`, optional `tags`, `metadata`, `source`, `format`) → 201 |
| GET | `/documents?category=&status=&tag=` | List documents (without full text) |
| GET | `/documents/{id}` | Full document |
| PATCH | `/documents/{id}` | Update fields; text/title changes re-run the pipeline |
| DELETE | `/documents/{id}` | Delete document and its tasks |
| GET | `/documents/{id}/report` | Markdown report |
| GET | `/documents/{id}/redact` | Redacted text + compliance summary |
| GET | `/documents/{id}/similar` | Most similar documents |
| POST | `/documents/{id}/transition` | `{"status": "in_review", "actor": "reviewer"}` |
| GET/POST | `/search?q=` or `{"query": "...", "category": "..."}` | Ranked hits with snippets |
| GET | `/stats` | Corpus statistics |
| GET | `/report` | Markdown corpus report |
| GET | `/duplicates` | Exact/near-duplicate pairs |
| GET | `/export.csv`, `/export.json` | Exports |
| POST | `/tasks` | `{"title": "...", "document_id": "...", "assignee": "...", "priority": "high"}` |
| GET | `/tasks?document_id=&status=` | Tasks + summary |
| PATCH | `/tasks/{id}` | Update status/assignee/priority, add note |
| GET | `/templates` | Built-in templates + placeholders |
| POST | `/templates/render` | `{"name": "memo", "values": {...}}` |

## Errors

Errors are JSON: `{"error": "..."}` (validation errors add `"field"`).
Status codes: `400` validation, `404` not found / unknown route,
`409` workflow/conflict errors.

## Example

```python
from document_intelligence import DocumentIntelligenceAPI
api = DocumentIntelligenceAPI()
status, doc = api.handle("POST", "/documents", {
    "title": "Invoice INV-1042",
    "text": "Invoice INV-1042. Amount due: $1,250.00. Total payment due. Tax included.",
})
print(status, doc["category"], doc["fields"]["amounts"])
status, hits = api.handle("GET", "/search", query={"q": "invoice payment"})
```
