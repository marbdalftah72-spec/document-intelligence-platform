"""Transparent keyword-based document classification."""
from .models import Classification
from .utils import tokenize

CATEGORY_KEYWORDS = {
    "invoice": {"invoice","bill","amount","due","subtotal","tax","payment","total","receipt","billing"},
    "contract": {"agreement","contract","party","parties","clause","terms","obligations","signature","effective","whereas"},
    "resume": {"experience","education","skills","employment","career","qualifications","references","objective","achievements"},
    "report": {"report","findings","analysis","results","conclusion","quarterly","metrics","summary","recommendations"},
    "email": {"dear","regards","sincerely","subject","hello","thanks","attached","please","team"},
    "policy": {"policy","procedure","compliance","must","prohibited","guidelines","employees","security","rules"},
    "research": {"study","hypothesis","methodology","experiment","data","research","abstract","findings","variables"},
    "proposal": {"proposal","propose","scope","deliverables","timeline","budget","objectives","solution","milestones"},
    "memo": {"memo","memorandum","announcement","reminder","meeting","agenda","update","notice"},
}

def classify_text(text, title=""):
    tokens = tokenize(f"{title} {title} {text}")
    if not tokens: return Classification("other", 0.0, {})
    counts = {}
    for tok in tokens: counts[tok] = counts.get(tok, 0) + 1
    raw = {}
    for cat, words in CATEGORY_KEYWORDS.items():
        raw[cat] = sum(min(counts.get(w, 0), 5) for w in words)
    total = sum(raw.values())
    if total == 0: return Classification("other", 0.25, {k: 0.0 for k in raw})
    scores = {k: round(v / total, 4) for k, v in sorted(raw.items(), key=lambda x: -x[1])}
    best = max(raw, key=raw.get)
    # Confidence blends share of evidence with absolute evidence strength.
    confidence = round(min(0.99, 0.35 + 0.65 * scores[best]) if raw[best] >= 3 else 0.4 + scores[best] * 0.3, 4)
    if raw[best] < 2: return Classification("other", 0.35, scores)
    return Classification(best, confidence, scores)

def classify_document(doc):
    result = classify_text(doc.text, doc.title)
    doc.category = result.category
    doc.classification = result.to_dict()
    return result

def category_keywords(category):
    return sorted(CATEGORY_KEYWORDS.get(category, set()))
