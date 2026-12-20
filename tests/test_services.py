import json, os, tempfile, unittest
from datetime import datetime, timedelta, timezone
from document_intelligence.analytics import corpus_stats, find_duplicates, similar_documents, vocabulary
from document_intelligence.errors import WorkflowError, NotFoundError
from document_intelligence.models import Document
from document_intelligence.persistence import JsonRepository
from document_intelligence.pipeline import Pipeline
from document_intelligence.reporting import document_report, corpus_report, export_csv, export_json, export_html
from document_intelligence.search import SearchIndex
from document_intelligence.workflow import transition, can_transition, create_task, update_task, is_overdue, task_summary

def make_doc(title, text, **kw):
    return Pipeline().process_text(text, title=title, **kw)

REPORT = "Quarterly report findings analysis metrics results conclusion recommendations summary quarterly."
INVOICE = "Invoice INV-9 bill amount due subtotal tax total payment billing receipt invoice."

class TestPipelineSearch(unittest.TestCase):
    def test_pipeline_end_to_end(self):
        doc = make_doc("Invoice INV-9", INVOICE + " Contact billing@example.com on 2026-01-15.")
        self.assertEqual(doc.category, "invoice"); self.assertEqual(doc.status, "processed")
        self.assertTrue(doc.summary); self.assertTrue(doc.keywords)
        self.assertIn("billing@example.com", doc.fields["emails"])
        self.assertIn("compliance", doc.metadata)
    def test_pipeline_batch(self):
        result = Pipeline().process_batch([{"title":"A","text":REPORT},{"title":"B","text":""}])
        self.assertEqual(result["processed"], 1); self.assertEqual(result["failed"], 1)
    def test_search_ranking_and_filters(self):
        idx = SearchIndex()
        idx.add(make_doc("Report", REPORT)); idx.add(make_doc("Invoice", INVOICE))
        hits = idx.search("quarterly report metrics")
        self.assertEqual(hits[0].title, "Report"); self.assertTrue(hits[0].snippet)
        self.assertEqual(idx.search("invoice", category="report"), [])
        self.assertEqual(len(idx), 2); self.assertGreater(idx.stats()["terms"], 5)
    def test_search_remove_and_suggest(self):
        idx = SearchIndex(); doc = make_doc("Report", REPORT); idx.add(doc)
        self.assertIn("quarterly", idx.suggest_terms("quart"))
        self.assertTrue(idx.remove(doc.id)); self.assertEqual(idx.search("quarterly"), [])
    def test_search_empty_query(self): self.assertEqual(SearchIndex().search(""), [])

class TestWorkflowPersistence(unittest.TestCase):
    def test_transitions(self):
        doc = make_doc("Report", REPORT)
        self.assertTrue(can_transition("processed", "in_review"))
        transition(doc, "in_review", actor="reviewer"); transition(doc, "approved")
        self.assertEqual(doc.status, "approved")
        self.assertEqual(len(doc.metadata["workflow_history"]), 4)  # pipeline x2 + review + approve
    def test_invalid_transition(self):
        doc = Document(title="T", text="body", status="ingested")
        with self.assertRaises(WorkflowError): transition(doc, "approved")
    def test_tasks_and_overdue(self):
        task = create_task("Review", "doc_1", assignee="Alex", priority="urgent")
        self.assertFalse(is_overdue(task))
        task.due_at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        self.assertTrue(is_overdue(task))
        update_task(task, status="done", note="finished")
        self.assertFalse(is_overdue(task)); self.assertEqual(task.notes[0]["note"], "finished")
        self.assertEqual(task_summary([task])["by_status"], {"done": 1})
    def test_repository_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonRepository(os.path.join(tmp, "sub", "data.json"))
            doc = make_doc("Report", REPORT); repo.save_document(doc)
            repo.save_task(create_task("Review", doc.id))
            loaded = repo.load_documents()
            self.assertEqual(loaded[0].id, doc.id); self.assertEqual(loaded[0].category, doc.category)
            self.assertEqual(repo.counts(), {"documents": 1, "tasks": 1})
            self.assertEqual(repo.get_document(doc.id).title, "Report")
            repo.delete_document(doc.id)
            self.assertEqual(repo.counts(), {"documents": 0, "tasks": 0})
            with self.assertRaises(NotFoundError): repo.get_document(doc.id)

class TestAnalyticsReporting(unittest.TestCase):
    def setUp(self):
        self.docs = [make_doc("Report A", REPORT), make_doc("Report B", REPORT),
                     make_doc("Invoice", INVOICE)]
    def test_corpus_stats(self):
        stats = corpus_stats(self.docs)
        self.assertEqual(stats["documents"], 3); self.assertGreater(stats["total_words"], 0)
        cats = {r["value"] for r in stats["by_category"]}
        self.assertIn("report", cats); self.assertIn("invoice", cats)
    def test_empty_stats(self): self.assertEqual(corpus_stats([])["documents"], 0)
    def test_duplicates_exact(self):
        pairs = find_duplicates(self.docs)
        self.assertTrue(any(p["exact"] for p in pairs))
    def test_similar_and_vocabulary(self):
        sims = similar_documents(self.docs[0], self.docs)
        self.assertEqual(sims[0]["similarity"], 1.0)
        self.assertTrue(vocabulary(self.docs, limit=5))
    def test_reports_and_exports(self):
        self.assertIn("# Report A", document_report(self.docs[0]))
        self.assertIn("Corpus Report", corpus_report(self.docs))
        self.assertIn("title", export_csv(self.docs).splitlines()[0])
        parsed = json.loads(export_json(self.docs))
        self.assertEqual(len(parsed), 3); self.assertNotIn("text", parsed[0])
        self.assertIn("<table", export_html(self.docs))

if __name__ == "__main__": unittest.main()
