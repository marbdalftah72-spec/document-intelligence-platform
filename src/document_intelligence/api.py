"""API-like interface: an in-process service plus a tiny WSGI app.

The service can be embedded in any framework; ``handle`` routes
(method, path, body) triples without needing a web server, and
``wsgi_app`` exposes the same routes over HTTP using only the stdlib.
"""
import json, re
from urllib.parse import parse_qs, urlparse
from .analytics import corpus_stats, find_duplicates, similar_documents
from .compliance import compliance_report, redact_text
from .config import PlatformConfig
from .errors import NotFoundError, ValidationError, DocumentIntelligenceError
from .models import Document
from .persistence import JsonRepository
from .pipeline import Pipeline
from .reporting import corpus_report, document_report, export_csv, export_json
from .search import SearchIndex
from .templates import list_templates, render_builtin
from .validation import validate_document_payload
from .workflow import create_task, task_summary, transition, update_task

class DocumentIntelligenceAPI:
    def __init__(self, config=None, repository=None):
        self.config = (config or PlatformConfig()).validate()
        self.pipeline = Pipeline(self.config)
        self.repository = repository
        self.documents = {}
        self.tasks = {}
        self.index = SearchIndex()
        if repository:
            for doc in repository.load_documents():
                self.documents[doc.id] = doc; self.index.add(doc)
            for task in repository.load_tasks():
                self.tasks[task.id] = task

    # -- documents ------------------------------------------------------
    def create_document(self, payload):
        data = validate_document_payload(payload, self.config)
        doc = self.pipeline.process_text(data.pop("text"), title=data.pop("title"), **data)
        self.documents[doc.id] = doc; self.index.add(doc); self._persist(doc)
        return doc
    def get_document(self, doc_id):
        doc = self.documents.get(doc_id)
        if not doc: raise NotFoundError(f"document not found: {doc_id}")
        return doc
    def list_documents(self, category=None, status=None, tag=None, limit=100, offset=0):
        docs = sorted(self.documents.values(), key=lambda d: d.created_at)
        if category: docs = [d for d in docs if d.category == category]
        if status: docs = [d for d in docs if d.status == status]
        if tag: docs = [d for d in docs if tag.lower() in d.tags]
        return docs[offset:offset+limit]
    def update_document(self, doc_id, payload):
        doc = self.get_document(doc_id)
        data = validate_document_payload(payload, self.config, partial=True)
        for key, value in data.items(): setattr(doc, key, value)
        if "text" in data or "title" in data:
            doc.status = "ingested"; self.pipeline.process(doc); self.index.add(doc)
        doc.touch(); self._persist(doc)
        return doc
    def delete_document(self, doc_id):
        self.get_document(doc_id)
        del self.documents[doc_id]; self.index.remove(doc_id)
        self.tasks = {k: t for k, t in self.tasks.items() if t.document_id != doc_id}
        if self.repository: self.repository.delete_document(doc_id)
        return True
    def transition_document(self, doc_id, target, actor=""):
        doc = transition(self.get_document(doc_id), target, actor=actor)
        self._persist(doc); return doc
    def _persist(self, doc):
        if self.repository: self.repository.save_document(doc)

    # -- intelligence ---------------------------------------------------
    def search(self, query, **filters):
        return [h.to_dict() for h in self.index.search(query, **filters)]
    def stats(self): return corpus_stats(list(self.documents.values()))
    def duplicates(self, threshold=0.9):
        return find_duplicates(list(self.documents.values()), threshold)
    def similar(self, doc_id, limit=5):
        return similar_documents(self.get_document(doc_id), list(self.documents.values()), limit)
    def redact(self, doc_id):
        doc = self.get_document(doc_id)
        return {"document_id": doc.id, "redacted_text": redact_text(doc.text),
                "compliance": compliance_report(doc)}

    # -- tasks ----------------------------------------------------------
    def create_task(self, payload):
        doc = self.get_document(payload.get("document_id", ""))
        task = create_task(payload.get("title",""), doc.id,
                           assignee=payload.get("assignee",""),
                           priority=payload.get("priority","normal"))
        self.tasks[task.id] = task
        if self.repository: self.repository.save_task(task)
        return task
    def list_tasks(self, document_id=None, status=None):
        tasks = list(self.tasks.values())
        if document_id: tasks = [t for t in tasks if t.document_id == document_id]
        if status: tasks = [t for t in tasks if t.status == status]
        return tasks
    def update_task(self, task_id, payload):
        task = self.tasks.get(task_id)
        if not task: raise NotFoundError(f"task not found: {task_id}")
        update_task(task, status=payload.get("status"), assignee=payload.get("assignee"),
                    note=payload.get("note"), priority=payload.get("priority"))
        if self.repository: self.repository.save_task(task)
        return task

    # -- routing --------------------------------------------------------
    def handle(self, method, path, body=None, query=None):
        """Route a request; returns (status_code, payload_dict)."""
        method, body, query = method.upper(), body or {}, query or {}
        try:
            return self._route(method, path.rstrip("/") or "/", body, query)
        except NotFoundError as e: return 404, {"error": str(e)}
        except ValidationError as e: return 400, {"error": str(e), "field": e.field}
        except DocumentIntelligenceError as e: return 409, {"error": str(e)}

    def _route(self, method, path, body, query):
        m = re.match(r"^/documents/([^/]+)(?:/(report|redact|similar|transition))?$", path)
        if path == "/health" and method == "GET":
            return 200, {"status": "ok", "documents": len(self.documents), "tasks": len(self.tasks)}
        if path == "/documents" and method == "POST":
            return 201, self.create_document(body).to_dict()
        if path == "/documents" and method == "GET":
            docs = self.list_documents(category=query.get("category"), status=query.get("status"),
                                       tag=query.get("tag"))
            return 200, {"documents": [d.to_dict(include_text=False) for d in docs], "count": len(docs)}
        if path == "/search" and method in ("GET","POST"):
            q = body.get("query") or query.get("q", "")
            return 200, {"query": q, "hits": self.search(q, category=body.get("category") or query.get("category"))}
        if path == "/stats" and method == "GET": return 200, self.stats()
        if path == "/report" and method == "GET":
            return 200, {"markdown": corpus_report(list(self.documents.values()))}
        if path == "/duplicates" and method == "GET": return 200, {"pairs": self.duplicates()}
        if path == "/templates" and method == "GET": return 200, {"templates": list_templates()}
        if path == "/templates/render" and method == "POST":
            return 200, {"text": render_builtin(body.get("name",""), body.get("values",{}))}
        if path == "/export.csv" and method == "GET":
            return 200, {"csv": export_csv(list(self.documents.values()))}
        if path == "/export.json" and method == "GET":
            return 200, {"json": export_json(list(self.documents.values()))}
        if path == "/tasks" and method == "POST": return 201, self.create_task(body).to_dict()
        if path == "/tasks" and method == "GET":
            tasks = self.list_tasks(document_id=query.get("document_id"), status=query.get("status"))
            return 200, {"tasks": [t.to_dict() for t in tasks], "summary": task_summary(tasks)}
        tm = re.match(r"^/tasks/([^/]+)$", path)
        if tm and method == "PATCH": return 200, self.update_task(tm.group(1), body).to_dict()
        if m:
            doc_id, action = m.group(1), m.group(2)
            if action is None and method == "GET": return 200, self.get_document(doc_id).to_dict()
            if action is None and method == "PATCH": return 200, self.update_document(doc_id, body).to_dict()
            if action is None and method == "DELETE":
                self.delete_document(doc_id); return 200, {"deleted": doc_id}
            if action == "report" and method == "GET":
                return 200, {"markdown": document_report(self.get_document(doc_id))}
            if action == "redact" and method == "GET": return 200, self.redact(doc_id)
            if action == "similar" and method == "GET": return 200, {"similar": self.similar(doc_id)}
            if action == "transition" and method == "POST":
                doc = self.transition_document(doc_id, body.get("status",""), actor=body.get("actor",""))
                return 200, doc.to_dict(include_text=False)
        return 404, {"error": f"no route for {method} {path}"}

def make_wsgi_app(api=None):
    api = api or DocumentIntelligenceAPI()
    def app(environ, start_response):
        parsed = urlparse(environ.get("PATH_INFO", "/"))
        query = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING","")).items()}
        length = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(length) if length else b""
        body = json.loads(raw.decode("utf-8")) if raw else {}
        status, payload = api.handle(environ.get("REQUEST_METHOD","GET"), parsed.path, body, query)
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        start_response(f"{status} {'OK' if status < 400 else 'Error'}",
                       [("Content-Type", "application/json"), ("Content-Length", str(len(data)))])
        return [data]
    return app
