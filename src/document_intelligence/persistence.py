"""JSON persistence for documents and tasks (atomic writes)."""
import json, os, tempfile
from .errors import PersistenceError, NotFoundError
from .models import Document, WorkflowTask

class JsonRepository:
    def __init__(self, path):
        self.path = str(path)
    def _read(self):
        if not os.path.exists(self.path): return {"documents": [], "tasks": []}
        try:
            with open(self.path, encoding="utf-8") as fh: data = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            raise PersistenceError(f"cannot read repository {self.path}: {e}")
        if not isinstance(data, dict): raise PersistenceError("repository file must contain an object")
        data.setdefault("documents", []); data.setdefault("tasks", [])
        return data
    def _write(self, data):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except OSError as e:
            if os.path.exists(tmp): os.unlink(tmp)
            raise PersistenceError(f"cannot write repository {self.path}: {e}")
    # documents ---------------------------------------------------------
    def save_document(self, doc):
        data = self._read()
        docs = [d for d in data["documents"] if d.get("id") != doc.id]
        docs.append(doc.to_dict()); data["documents"] = docs; self._write(data)
        return doc
    def save_documents(self, docs):
        data = self._read(); by_id = {d.get("id"): d for d in data["documents"]}
        for doc in docs: by_id[doc.id] = doc.to_dict()
        data["documents"] = list(by_id.values()); self._write(data)
        return len(docs)
    def load_documents(self):
        return [Document.from_dict(d) for d in self._read()["documents"]]
    def get_document(self, doc_id):
        for d in self._read()["documents"]:
            if d.get("id") == doc_id: return Document.from_dict(d)
        raise NotFoundError(f"document not found: {doc_id}")
    def delete_document(self, doc_id):
        data = self._read(); before = len(data["documents"])
        data["documents"] = [d for d in data["documents"] if d.get("id") != doc_id]
        data["tasks"] = [t for t in data["tasks"] if t.get("document_id") != doc_id]
        if len(data["documents"]) == before: raise NotFoundError(f"document not found: {doc_id}")
        self._write(data); return True
    # tasks -------------------------------------------------------------
    def save_task(self, task):
        data = self._read()
        tasks = [t for t in data["tasks"] if t.get("id") != task.id]
        tasks.append(task.to_dict()); data["tasks"] = tasks; self._write(data)
        return task
    def load_tasks(self):
        return [WorkflowTask.from_dict(t) for t in self._read()["tasks"]]
    def counts(self):
        data = self._read()
        return {"documents": len(data["documents"]), "tasks": len(data["tasks"])}
    def clear(self):
        self._write({"documents": [], "tasks": []})
