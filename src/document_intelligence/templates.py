"""Simple, safe document templates with {{placeholder}} substitution."""
import re
from .errors import ValidationError

BUILTIN_TEMPLATES = {
    "memo": "# Memo: {{title}}\n\nTo: {{recipient}}\nFrom: {{sender}}\nDate: {{date}}\n\n{{body}}\n",
    "report": "# {{title}}\n\n## Summary\n{{summary}}\n\n## Findings\n{{findings}}\n\n## Recommendations\n{{recommendations}}\n",
    "invoice": "Invoice {{reference}}\n\nBilled to: {{recipient}}\nDate: {{date}}\nAmount due: {{amount}}\n\n{{body}}\n",
    "letter": "Dear {{recipient}},\n\n{{body}}\n\nBest regards,\n{{sender}}\n",
    "proposal": "# Proposal: {{title}}\n\n## Objectives\n{{objectives}}\n\n## Scope\n{{scope}}\n\n## Timeline\n{{timeline}}\n",
}
_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")

def placeholders(template):
    return sorted(set(_PLACEHOLDER.findall(template or "")))

def render_template(template, values, strict=True):
    values = dict(values or {})
    missing = [p for p in placeholders(template) if p not in values]
    if missing and strict:
        raise ValidationError(f"missing template values: {', '.join(missing)}", "template")
    return _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), "")), template or "")

def render_builtin(name, values, strict=True):
    if name not in BUILTIN_TEMPLATES:
        raise ValidationError(f"unknown template: {name}", "template")
    return render_template(BUILTIN_TEMPLATES[name], values, strict=strict)

def list_templates():
    return [{"name": name, "placeholders": placeholders(t)}
            for name, t in sorted(BUILTIN_TEMPLATES.items())]
