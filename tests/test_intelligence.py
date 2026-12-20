import unittest
from document_intelligence.classification import classify_text, category_keywords
from document_intelligence.compliance import detect_sensitive, redact_text, compliance_report, is_expired
from document_intelligence.entities import extract_entities, entities_by_label
from document_intelligence.extraction import (extract_emails, extract_urls, extract_dates,
    extract_amounts, extract_references, extract_key_values, extract_action_items, extract_fields)
from document_intelligence.models import Document
from document_intelligence.summarization import summarize, extract_keywords, bullet_summary, title_suggestion
from document_intelligence.templates import render_template, render_builtin, list_templates, placeholders
from document_intelligence.errors import ValidationError

INVOICE = ("Invoice INV-1042. Bill to Northwind Traders. Subtotal $1,150.00 tax $100.00. "
           "Amount due $1,250.00. Total payment due within 30 days. Billing reference INV-1042.")
REPORT = ("Quarterly report. The report findings and analysis show metrics improving. "
          "Results and conclusion include recommendations. Summary of quarterly metrics analysis.")

class TestClassification(unittest.TestCase):
    def test_invoice(self): self.assertEqual(classify_text(INVOICE).category, "invoice")
    def test_report(self): self.assertEqual(classify_text(REPORT).category, "report")
    def test_contract(self):
        text = "This agreement contract between the parties sets obligations, clause terms and signature. Whereas the party agrees."
        self.assertEqual(classify_text(text).category, "contract")
    def test_other_for_gibberish(self): self.assertEqual(classify_text("zzz qqq xxx").category, "other")
    def test_confidence_range(self):
        c = classify_text(INVOICE); self.assertTrue(0 < c.confidence <= 0.99); self.assertIn("invoice", c.scores)
    def test_category_keywords(self): self.assertIn("invoice", category_keywords("invoice"))

class TestExtraction(unittest.TestCase):
    TEXT = ("Contact Ops@Example.com or visit https://example.com/docs by 2026-01-15. "
            "Total: $1,250.00 (12% tax). Reference INV-1042.\nOwner: Alex Rivera\n"
            "TODO: send the report\n- [ ] book the room")
    def test_emails(self): self.assertEqual(extract_emails(self.TEXT), ["ops@example.com"])
    def test_urls(self): self.assertEqual(extract_urls(self.TEXT), ["https://example.com/docs"])
    def test_dates(self): self.assertIn("2026-01-15", extract_dates(self.TEXT))
    def test_amounts(self): self.assertIn("$1,250.00", extract_amounts(self.TEXT))
    def test_references(self): self.assertIn("INV-1042", extract_references(self.TEXT))
    def test_key_values(self): self.assertEqual(extract_key_values(self.TEXT)["owner"], "Alex Rivera")
    def test_action_items(self):
        items = extract_action_items(self.TEXT)
        self.assertIn("send the report", items); self.assertIn("book the room", items)
    def test_extract_fields_keys(self):
        fields = extract_fields(self.TEXT)
        for k in ("emails","urls","dates","amounts","percentages","references","key_values","action_items","headings"):
            self.assertIn(k, fields)

class TestEntitiesSummarization(unittest.TestCase):
    def test_entities_labels(self):
        text = "Alex Rivera from Northwind Technologies emailed ops@example.com on 2026-01-15 about $500.00."
        labels = entities_by_label(extract_entities(text))
        self.assertIn("EMAIL", labels); self.assertIn("DATE", labels); self.assertIn("MONEY", labels)
        self.assertTrue(any("Northwind" in v for v in labels.get("ORGANIZATION", [])))
    def test_summarize_limits_sentences(self):
        text = " ".join(f"Sentence number {i} about document analysis and metrics." for i in range(10))
        self.assertLessEqual(summarize(text, sentences=2).count("Sentence"), 2)
    def test_summarize_short(self): self.assertEqual(summarize("Only one.", sentences=3), "Only one.")
    def test_keywords(self):
        kw = extract_keywords("search search search index index documents", limit=2)
        self.assertEqual(kw[0], "search")
    def test_bullet_summary(self):
        self.assertTrue(all(b.startswith("- ") for b in bullet_summary(REPORT, bullets=2)))
    def test_title_suggestion(self): self.assertTrue(title_suggestion(REPORT))

class TestComplianceTemplates(unittest.TestCase):
    def test_detect_email_and_card(self):
        findings = detect_sensitive("mail a@example.com card 4242 4242 4242 4242 end")
        types = {f["type"] for f in findings}
        self.assertIn("email", types); self.assertIn("payment_card", types)
    def test_invalid_card_not_flagged(self):
        types = {f["type"] for f in detect_sensitive("number 1234 5678 9012 3456 here")}
        self.assertNotIn("payment_card", types)
    def test_redact(self):
        out = redact_text("mail a@example.com please")
        self.assertNotIn("a@example.com", out); self.assertIn("REDACTED", out)
    def test_compliance_report_clean(self):
        doc = Document(title="T", text="Nothing sensitive in this plain document text.")
        self.assertTrue(compliance_report(doc)["clean"])
    def test_retention_expiry(self):
        doc = Document(title="T", text="x", created_at="2020-01-01T00:00:00+00:00")
        self.assertTrue(is_expired(doc, retention_days=365))
    def test_render_template(self):
        self.assertEqual(render_template("Hi {{name}}", {"name": "Alex"}), "Hi Alex")
    def test_render_missing_strict(self):
        with self.assertRaises(ValidationError): render_template("Hi {{name}}", {})
    def test_render_builtin_and_list(self):
        out = render_builtin("memo", {"title":"T","recipient":"Team","sender":"Alex","date":"2026-01-01","body":"Hello"})
        self.assertIn("Memo: T", out)
        self.assertGreaterEqual(len(list_templates()), 5)
        self.assertIn("title", placeholders("{{ title }}"))

if __name__ == "__main__": unittest.main()
