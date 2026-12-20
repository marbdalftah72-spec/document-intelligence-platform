import io, json, os, tempfile, unittest
from contextlib import redirect_stdout
from document_intelligence import DocumentIntelligenceAPI, make_wsgi_app
from document_intelligence.cli import main as cli_main
from document_intelligence.persistence import JsonRepository

REPORT = {"title": "Quarterly Report",
          "text": "Quarterly report findings analysis metrics results conclusion recommendations. "
                  "Contact ops@example.com on 2026-01-15 for the quarterly data.",
          "tags": ["ops"]}
INVOICE = {"title": "Invoice INV-9",
           "text": "Invoice INV-9 bill amount due subtotal tax total payment billing receipt."}

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.api = DocumentIntelligenceAPI()
        self.doc = self.api.create_document(dict(REPORT))
        self.api.create_document(dict(INVOICE))
    def test_create_processes(self):
        self.assertEqual(self.doc.category, "report"); self.assertEqual(self.doc.status, "processed")
    def test_list_filters(self):
        self.assertEqual(len(self.api.list_documents(category="invoice")), 1)
        self.assertEqual(len(self.api.list_documents(tag="ops")), 1)
    def test_update_reprocesses(self):
        updated = self.api.update_document(self.doc.id, {"text": INVOICE["text"]})
        self.assertEqual(updated.category, "invoice")
    def test_delete(self):
        self.api.delete_document(self.doc.id)
        self.assertEqual(len(self.api.list_documents()), 1)
        self.assertEqual(self.api.search("quarterly"), [])
    def test_search_and_stats(self):
        hits = self.api.search("quarterly metrics")
        self.assertEqual(hits[0]["title"], "Quarterly Report")
        self.assertEqual(self.api.stats()["documents"], 2)
    def test_tasks_flow(self):
        task = self.api.create_task({"title": "Review", "document_id": self.doc.id, "priority": "high"})
        self.api.update_task(task.id, {"status": "in_progress", "assignee": "Alex"})
        tasks = self.api.list_tasks(document_id=self.doc.id)
        self.assertEqual(tasks[0].status, "in_progress")
    def test_router_health_and_crud(self):
        status, payload = self.api.handle("GET", "/health")
        self.assertEqual(status, 200); self.assertEqual(payload["documents"], 2)
        status, created = self.api.handle("POST", "/documents", dict(INVOICE))
        self.assertEqual(status, 201)
        status, fetched = self.api.handle("GET", f"/documents/{created['id']}")
        self.assertEqual(status, 200); self.assertEqual(fetched["id"], created["id"])
        status, _ = self.api.handle("DELETE", f"/documents/{created['id']}")
        self.assertEqual(status, 200)
    def test_router_errors(self):
        self.assertEqual(self.api.handle("GET", "/documents/nope")[0], 404)
        self.assertEqual(self.api.handle("POST", "/documents", {"title": "x"})[0], 400)
        self.assertEqual(self.api.handle("GET", "/unknown")[0], 404)
        status, _ = self.api.handle("POST", f"/documents/{self.doc.id}/transition", {"status": "archived"})
        self.assertEqual(status, 200)  # processed -> archived is allowed
        status, _ = self.api.handle("POST", f"/documents/{self.doc.id}/transition", {"status": "approved"})
        self.assertEqual(status, 409)  # archived -> approved is not
    def test_router_search_report_templates(self):
        status, payload = self.api.handle("GET", "/search", query={"q": "invoice payment"})
        self.assertEqual(status, 200); self.assertTrue(payload["hits"])
        self.assertIn("markdown", self.api.handle("GET", "/report")[1])
        self.assertIn("templates", self.api.handle("GET", "/templates")[1])
        status, payload = self.api.handle("POST", "/templates/render",
            {"name": "letter", "values": {"recipient": "Team", "body": "Hello", "sender": "Alex"}})
        self.assertIn("Dear Team", payload["text"])
    def test_router_redact_similar_duplicates(self):
        status, payload = self.api.handle("GET", f"/documents/{self.doc.id}/redact")
        self.assertNotIn("ops@example.com", payload["redacted_text"])
        self.assertEqual(self.api.handle("GET", f"/documents/{self.doc.id}/similar")[0], 200)
        self.assertEqual(self.api.handle("GET", "/duplicates")[0], 200)
        self.assertIn("csv", self.api.handle("GET", "/export.csv")[1])
    def test_persistence_across_instances(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.json")
            api1 = DocumentIntelligenceAPI(repository=JsonRepository(path))
            doc = api1.create_document(dict(REPORT))
            api2 = DocumentIntelligenceAPI(repository=JsonRepository(path))
            self.assertEqual(api2.get_document(doc.id).title, "Quarterly Report")
            self.assertTrue(api2.search("quarterly"))
    def test_wsgi_app(self):
        app = make_wsgi_app(self.api)
        captured = {}
        def start_response(status, headers): captured["status"] = status
        body = b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/health",
                             "QUERY_STRING": "", "CONTENT_LENGTH": "0",
                             "wsgi.input": io.BytesIO(b"")}, start_response))
        self.assertTrue(captured["status"].startswith("200"))
        self.assertEqual(json.loads(body)["status"], "ok")

class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf): code = cli_main(argv)
        return code, buf.getvalue()
    def test_demo(self):
        code, out = self.run_cli(["demo"])
        self.assertEqual(code, 0); self.assertIn("Corpus Report", out)
    def test_classify_and_extract(self):
        code, out = self.run_cli(["classify", INVOICE["text"]])
        self.assertEqual(json.loads(out)["category"], "invoice")
        code, out = self.run_cli(["extract", "Mail ops@example.com total $500.00"])
        self.assertIn("ops@example.com", out)
    def test_ingest_search_report_with_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "report.txt"); db = os.path.join(tmp, "data.json")
            with open(src, "w", encoding="utf-8") as fh: fh.write(REPORT["title"] + "\n\n" + REPORT["text"])
            code, out = self.run_cli(["--db", db, "ingest", src, "--tags", "ops,quarterly"])
            self.assertEqual(code, 0); self.assertIn("Quarterly Report", out)
            code, out = self.run_cli(["--db", db, "search", "quarterly metrics"])
            self.assertIn("Quarterly Report", out)
            code, out = self.run_cli(["--db", db, "report"])
            self.assertIn("Documents: 1", out)
            code, out = self.run_cli(["--db", db, "export-csv"])
            self.assertIn("Quarterly Report", out)
    def test_summarize_and_templates(self):
        code, out = self.run_cli(["summarize", REPORT["text"]])
        self.assertEqual(code, 0); self.assertIn("Keywords:", out)
        code, out = self.run_cli(["templates"])
        self.assertIn("memo", out)
    def test_cli_error_code(self):
        code, _ = self.run_cli(["--db", "/nonexistent-dir-xyz/data.json", "show", "doc_nope"])
        self.assertEqual(code, 1)

if __name__ == "__main__": unittest.main()
