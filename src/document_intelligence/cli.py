"""Command-line interface.

Examples:
    python -m document_intelligence demo
    python -m document_intelligence ingest notes.txt --db data.json
    python -m document_intelligence search "quarterly revenue" --db data.json
    python -m document_intelligence report --db data.json
"""
import argparse, json, sys
from .api import DocumentIntelligenceAPI, make_wsgi_app
from .classification import classify_text
from .extraction import extract_fields
from .ingestion import ingest_file, ingest_text
from .persistence import JsonRepository
from .pipeline import Pipeline
from .reporting import corpus_report, document_report, export_csv
from .summarization import summarize, extract_keywords
from .templates import list_templates, render_builtin

DEMO_DOCS = [
    {"title": "Quarterly Operations Report",
     "text": "Quarterly Operations Report\n\nThe quarterly report presents findings and analysis of operations metrics. "
             "Revenue analysis shows growth in every region. The report conclusion includes recommendations "
             "for the next quarter. Contact ops@example.com for the full data set dated 2026-01-15."},
    {"title": "Invoice INV-1042",
     "text": "Invoice INV-1042\n\nBill to: Northwind Traders\nAmount due: $1,250.00\nTax: $100.00\n"
             "Total payment due within 30 days. Billing reference INV-1042. Please send payment to billing@example.com."},
    {"title": "Platform Proposal",
     "text": "Proposal: Document Platform\n\nThis proposal defines objectives, scope, deliverables and timeline. "
             "The proposed solution includes ingestion, classification and search milestones. "
             "Budget and deliverables are detailed for each milestone."},
]

def _api(db):
    return DocumentIntelligenceAPI(repository=JsonRepository(db) if db else None)

def _print_json(data): print(json.dumps(data, ensure_ascii=False, indent=2))

def build_parser():
    p = argparse.ArgumentParser(prog="document-intelligence",
                                description="Document Intelligence Platform")
    p.add_argument("--db", default="", help="JSON repository path for persistent commands")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the built-in demo corpus")
    ing = sub.add_parser("ingest", help="ingest and process a file")
    ing.add_argument("file"); ing.add_argument("--title", default=None)
    ing.add_argument("--tags", default="", help="comma-separated tags")
    txt = sub.add_parser("analyze", help="analyze raw text")
    txt.add_argument("text"); txt.add_argument("--title", default=None)
    cls = sub.add_parser("classify", help="classify raw text"); cls.add_argument("text")
    ext = sub.add_parser("extract", help="extract fields from raw text"); ext.add_argument("text")
    summ = sub.add_parser("summarize", help="summarize raw text")
    summ.add_argument("text"); summ.add_argument("--sentences", type=int, default=3)
    sea = sub.add_parser("search", help="search stored documents"); sea.add_argument("query")
    sea.add_argument("--category", default=None)
    sub.add_parser("list", help="list stored documents")
    sub.add_parser("stats", help="corpus statistics")
    sub.add_parser("report", help="markdown corpus report")
    sub.add_parser("export-csv", help="export stored documents as CSV")
    show = sub.add_parser("show", help="show one stored document report"); show.add_argument("id")
    sub.add_parser("templates", help="list built-in templates")
    serve = sub.add_parser("serve", help="serve the WSGI API (stdlib wsgiref)")
    serve.add_argument("--host", default="127.0.0.1"); serve.add_argument("--port", type=int, default=8765)
    return p

def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return _run(args)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr); return 1

def _run(args):
    if args.command == "demo":
        api = _api(args.db)
        for item in DEMO_DOCS:
            if not any(d.title == item["title"] for d in api.documents.values()):
                api.create_document(item)
        print(corpus_report(list(api.documents.values())))
        print("Search 'quarterly report':")
        _print_json(api.search("quarterly report"))
        return 0
    if args.command == "ingest":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        if args.db:
            api = _api(args.db)
            raw = ingest_file(args.file, title=args.title, tags=tags)
            doc = api.create_document({"title": raw.title, "text": raw.text,
                                       "source": raw.source, "format": raw.format,
                                       "tags": tags, "metadata": raw.metadata})
        else:
            doc = Pipeline().process_file(args.file, title=args.title, tags=tags)
        print(document_report(doc)); return 0
    if args.command == "analyze":
        doc = Pipeline().process_text(args.text, title=args.title)
        print(document_report(doc)); return 0
    if args.command == "classify":
        _print_json(classify_text(args.text).to_dict()); return 0
    if args.command == "extract":
        _print_json(extract_fields(args.text)); return 0
    if args.command == "summarize":
        print(summarize(args.text, sentences=args.sentences))
        print("\nKeywords:", ", ".join(extract_keywords(args.text))); return 0
    if args.command == "templates":
        _print_json(list_templates()); return 0
    if args.command == "serve":
        from wsgiref.simple_server import make_server
        print(f"Serving on http://{args.host}:{args.port} (Ctrl-C to stop)")
        make_server(args.host, args.port, make_wsgi_app(_api(args.db))).serve_forever()
        return 0
    api = _api(args.db)
    if args.command == "search":
        _print_json(api.search(args.query, category=args.category)); return 0
    if args.command == "list":
        _print_json([d.to_dict(include_text=False) for d in api.list_documents()]); return 0
    if args.command == "stats":
        _print_json(api.stats()); return 0
    if args.command == "report":
        print(corpus_report(list(api.documents.values()))); return 0
    if args.command == "export-csv":
        print(export_csv(list(api.documents.values())), end=""); return 0
    if args.command == "show":
        print(document_report(api.get_document(args.id))); return 0
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
