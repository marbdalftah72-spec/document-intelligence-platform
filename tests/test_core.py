import unittest
from document_intelligence.config import PlatformConfig
from document_intelligence.errors import ValidationError, ConfigurationError, UnsupportedFormatError
from document_intelligence.models import Document
from document_intelligence.utils import (slugify, tokenize, sentence_split, chunk_text,
    cosine_similarity, jaccard, truncate, reading_time_minutes, content_hash)
from document_intelligence.validation import (validate_email, validate_tags, validate_category,
    quality_score, quality_issues, validate_document_payload)
from document_intelligence.preprocessing import (clean_text, strip_markdown, extract_headings,
    split_pages, structure, detect_language_hint)
from document_intelligence.ingestion import ingest_text, ingest_batch, detect_format

class TestUtils(unittest.TestCase):
    def test_slugify(self): self.assertEqual(slugify("Hello, World! 2026"), "hello-world-2026")
    def test_slugify_empty(self): self.assertEqual(slugify("!!!"), "document")
    def test_tokenize_stopwords(self):
        self.assertEqual(tokenize("The cat and the dog", remove_stopwords=True), ["cat", "dog"])
    def test_sentence_split(self):
        self.assertEqual(len(sentence_split("One here. Two there! Three?")), 3)
    def test_chunk_text(self):
        chunks = chunk_text("x" * 250, size=100, overlap=10)
        self.assertGreaterEqual(len(chunks), 3); self.assertTrue(all(len(c) <= 100 for c in chunks))
    def test_chunk_invalid(self):
        with self.assertRaises(ValueError): chunk_text("abc", size=10, overlap=10)
    def test_cosine_identical(self): self.assertEqual(cosine_similarity("alpha beta", "alpha beta"), 1.0)
    def test_cosine_disjoint(self): self.assertEqual(cosine_similarity("alpha beta", "gamma delta"), 0.0)
    def test_jaccard(self): self.assertAlmostEqual(jaccard([1,2],[2,3]), 1/3, places=3)
    def test_truncate(self): self.assertTrue(truncate("a"*50, 10).endswith("..."))
    def test_reading_time(self): self.assertGreater(reading_time_minutes("word " * 400), 1.9)
    def test_hash_stable(self): self.assertEqual(content_hash("x"), content_hash("x"))

class TestConfigValidation(unittest.TestCase):
    def test_config_roundtrip(self):
        cfg = PlatformConfig.from_dict(PlatformConfig().to_dict())
        self.assertEqual(cfg.chunk_size, 1200)
    def test_config_invalid(self):
        with self.assertRaises(ConfigurationError): PlatformConfig(chunk_size=10, chunk_overlap=10).validate()
    def test_validate_email(self): self.assertEqual(validate_email("A@Example.COM"), "a@example.com")
    def test_validate_email_bad(self):
        with self.assertRaises(ValidationError): validate_email("not-an-email")
    def test_validate_tags_dedupes(self): self.assertEqual(validate_tags(["A","a"," B "]), ["a","b"])
    def test_validate_category_bad(self):
        with self.assertRaises(ValidationError): validate_category("nope")
    def test_quality_score_range(self):
        self.assertTrue(0 <= quality_score("Short.") <= 1)
        self.assertGreater(quality_score("A proper sentence with several words in it. " * 20), 0.8)
    def test_quality_issues_empty(self): self.assertEqual(quality_issues(""), ["empty text"])
    def test_payload_requires_title_text(self):
        with self.assertRaises(ValidationError): validate_document_payload({"title": "x"})

class TestPreprocessingIngestion(unittest.TestCase):
    def test_clean_text(self): self.assertEqual(clean_text("a\r\n\r\n\r\nb  "), "a\n\nb")
    def test_strip_markdown(self):
        self.assertNotIn("#", strip_markdown("# Title\n\n**bold** [link](https://example.com)"))
    def test_headings(self):
        h = extract_headings("# One\n\n## Two\n\nbody")
        self.assertEqual([x["text"] for x in h], ["One", "Two"])
    def test_split_pages(self):
        pages = split_pages("para one\n\n" + "word " * 200, chars_per_page=300)
        self.assertGreater(len(pages), 1); self.assertEqual(pages[0]["number"], 1)
    def test_structure(self):
        s = structure("# Head\n\nFirst para here. Second sentence.\n\nAnother para.")
        self.assertEqual(s["paragraphs"], 3); self.assertGreaterEqual(s["sentences"], 2)
    def test_language_hint(self): self.assertEqual(detect_language_hint("the and of to in is for with"), "en")
    def test_detect_format(self):
        self.assertEqual(detect_format("a.MD"), "md"); self.assertEqual(detect_format("a.json"), "json")
    def test_ingest_text_title_from_body(self):
        doc = ingest_text("My Title Line\n\nBody text that is long enough to pass.")
        self.assertEqual(doc.title, "My Title Line"); self.assertTrue(doc.pages)
    def test_ingest_json(self):
        doc = ingest_text('{"title": "JSON Doc", "text": "Body of the json document here."}', fmt="json")
        self.assertEqual(doc.title, "JSON Doc")
    def test_ingest_csv(self):
        doc = ingest_text("name,city\nAlpha,Paris\nBeta,Rome", fmt="csv", title="Cities")
        self.assertIn("name: Alpha", doc.text)
    def test_ingest_unsupported(self):
        with self.assertRaises(UnsupportedFormatError): ingest_text("x", fmt="pdf")
    def test_ingest_batch_isolates_errors(self):
        docs, errors = ingest_batch([{"text": "Good document body text here."}, {"text": ""}])
        self.assertEqual(len(docs), 1); self.assertEqual(len(errors), 1)
    def test_document_tags_and_dict(self):
        doc = Document(title="T", text="hello world")
        doc.add_tag("News"); doc.add_tag("news")
        self.assertEqual(doc.tags, ["news"])
        self.assertEqual(doc.to_dict()["word_count"], 2)
        self.assertNotIn("text", doc.to_dict(include_text=False))

if __name__ == "__main__": unittest.main()
