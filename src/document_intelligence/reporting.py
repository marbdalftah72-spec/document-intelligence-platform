"""Human-readable reporting and CSV/JSON export."""
import csv, html, io, json
from .analytics import corpus_stats
from .compliance import compliance_report
from .entities import entities_by_label
from .utils import truncate

def document_report(doc):
    lines = [f"# {doc.title}", "",
             f"- ID: `{doc.id}`", f"- Category: {doc.category}",
             f"- Status: {doc.status}", f"- Format: {doc.format}",
             f"- Words: {doc.word_count}", f"- Quality score: {doc.quality_score}",
             f"- Tags: {', '.join(doc.tags) or 'none'}", "",
             "## Summary", "", doc.summary or "(no summary)", "",
             "## Keywords", "", ", ".join(doc.keywords) or "(none)", "",
             "## Extracted Fields", ""]
    for key, value in (doc.fields or {}).items():
        if value: lines.append(f"- **{key}**: {truncate(str(value), 300)}")
    lines += ["", "## Entities", ""]
    grouped = entities_by_label(doc.entities or [])
    if grouped:
        for label, values in grouped.items():
            lines.append(f"- **{label}**: {', '.join(values[:12])}")
    else:
        lines.append("(none)")
    comp = compliance_report(doc)
    lines += ["", "## Compliance", "",
              f"- Sensitive findings: {comp['findings']} (risk: {comp['risk']})", ""]
    return "\n".join(lines)

def corpus_report(docs):
    stats = corpus_stats(docs)
    lines = ["# Document Corpus Report", "",
             f"- Documents: {stats['documents']}",
             f"- Total words: {stats['total_words']}",
             f"- Average words: {stats['avg_words']}",
             f"- Average quality: {stats['avg_quality']}",
             f"- Documents with sensitive data: {stats['sensitive_documents']}", "",
             "## By Category", ""]
    for row in stats["by_category"]:
        lines.append(f"- {row['value']}: {row['count']} ({row['percent']}%)")
    lines += ["", "## By Status", ""]
    for row in stats["by_status"]:
        lines.append(f"- {row['value']}: {row['count']} ({row['percent']}%)")
    lines += ["", "## Top Keywords", "",
              ", ".join(k["term"] for k in stats["top_keywords"]) or "(none)", ""]
    return "\n".join(lines)

def export_csv(docs):
    buf = io.StringIO(); writer = csv.writer(buf)
    writer.writerow(["id","title","category","status","format","words","quality_score","tags","created_at"])
    for d in docs:
        writer.writerow([d.id, d.title, d.category, d.status, d.format, d.word_count,
                         d.quality_score, ";".join(d.tags), d.created_at])
    return buf.getvalue()

def export_json(docs, include_text=False):
    return json.dumps([d.to_dict(include_text=include_text) for d in docs],
                      ensure_ascii=False, indent=2)

def export_html(docs):
    rows = "".join(
        f"<tr><td>{html.escape(d.title)}</td><td>{html.escape(d.category)}</td>"
        f"<td>{html.escape(d.status)}</td><td>{d.word_count}</td>"
        f"<td>{html.escape(truncate(d.summary, 160))}</td></tr>" for d in docs)
    return ("<!DOCTYPE html>\n<html><head><meta charset='utf-8'>"
            "<title>Document Report</title></head><body>"
            "<h1>Document Report</h1><table border='1' cellspacing='0' cellpadding='6'>"
            "<tr><th>Title</th><th>Category</th><th>Status</th><th>Words</th><th>Summary</th></tr>"
            f"{rows}</table></body></html>\n")
