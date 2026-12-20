"""Compliance helpers: sensitive-data detection, redaction, retention."""
import re
from datetime import datetime, timedelta, timezone
from .extraction import EMAIL_RE

CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}\b")
SECRET_RE = re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|password|passwd|secret)\s*[:=]\s*\S+")

def _luhn_ok(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9: d -= 9
        total += d; alt = not alt
    return total % 10 == 0

def detect_sensitive(text):
    text = text or ""; findings = []
    for m in EMAIL_RE.finditer(text):
        findings.append({"type": "email", "value": m.group(0), "start": m.start(), "end": m.end()})
    for m in CARD_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            findings.append({"type": "payment_card", "value": m.group(0), "start": m.start(), "end": m.end()})
    for m in IBAN_RE.finditer(text):
        findings.append({"type": "iban", "value": m.group(0), "start": m.start(), "end": m.end()})
    for m in SECRET_RE.finditer(text):
        findings.append({"type": "credential", "value": m.group(0), "start": m.start(), "end": m.end()})
    return sorted(findings, key=lambda f: f["start"])

def redact_text(text, mask="[REDACTED]"):
    text = text or ""
    findings = detect_sensitive(text)
    for f in reversed(findings):
        label = f"[{f['type'].upper()}_REDACTED]" if mask == "[REDACTED]" else mask
        text = text[:f["start"]] + label + text[f["end"]:]
    return text

def compliance_report(doc):
    findings = detect_sensitive(doc.text)
    by_type = {}
    for f in findings: by_type[f["type"]] = by_type.get(f["type"], 0) + 1
    return {"document_id": doc.id, "title": doc.title, "findings": len(findings),
            "by_type": by_type, "clean": not findings,
            "risk": "high" if by_type.get("credential") or by_type.get("payment_card")
                    else "medium" if findings else "low"}

def retention_deadline(created_at, retention_days=365):
    try: created = datetime.fromisoformat(created_at)
    except (ValueError, TypeError): return ""
    if created.tzinfo is None: created = created.replace(tzinfo=timezone.utc)
    return (created + timedelta(days=retention_days)).isoformat()

def is_expired(doc, retention_days=365, at=None):
    deadline = retention_deadline(doc.created_at, retention_days)
    if not deadline: return False
    at = at or datetime.now(timezone.utc)
    return datetime.fromisoformat(deadline) < at
