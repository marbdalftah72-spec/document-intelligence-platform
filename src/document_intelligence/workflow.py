"""Review workflow: document states, tasks, assignments and SLAs."""
from datetime import datetime, timedelta, timezone
from .errors import WorkflowError, ValidationError
from .models import WorkflowTask, now_iso

TRANSITIONS = {
    "ingested": {"processing", "archived", "failed"},
    "processing": {"processed", "failed"},
    "processed": {"in_review", "approved", "archived"},
    "in_review": {"approved", "rejected", "processed"},
    "approved": {"archived", "in_review"},
    "rejected": {"in_review", "archived"},
    "archived": {"in_review"},
    "failed": {"processing", "archived"},
}
TASK_STATUSES = ("open","in_progress","blocked","done","cancelled")
PRIORITIES = ("low","normal","high","urgent")
SLA_HOURS = {"low": 120, "normal": 72, "high": 24, "urgent": 4}

def can_transition(current, target): return target in TRANSITIONS.get(current, set())
def transition(doc, target, actor=""):
    if target == doc.status: return doc
    if not can_transition(doc.status, target):
        raise WorkflowError(f"cannot move document from {doc.status} to {target}")
    previous = doc.status; doc.status = target; doc.touch()
    history = doc.metadata.setdefault("workflow_history", [])
    history.append({"from": previous, "to": target, "actor": actor, "at": now_iso()})
    return doc

def create_task(title, document_id, assignee="", priority="normal", due_hours=None):
    if not (title or "").strip(): raise ValidationError("task title must not be empty", "title")
    if priority not in PRIORITIES: raise ValidationError(f"unknown priority: {priority}", "priority")
    hours = SLA_HOURS[priority] if due_hours is None else due_hours
    due = datetime.now(timezone.utc) + timedelta(hours=hours)
    return WorkflowTask(title=title.strip(), document_id=document_id,
                        assignee=assignee.strip(), priority=priority, due_at=due.isoformat())

def update_task(task, status=None, assignee=None, note=None, priority=None):
    if status is not None:
        if status not in TASK_STATUSES: raise ValidationError(f"unknown task status: {status}", "status")
        task.status = status
    if priority is not None:
        if priority not in PRIORITIES: raise ValidationError(f"unknown priority: {priority}", "priority")
        task.priority = priority
    if assignee is not None: task.assignee = assignee.strip()
    if note: task.notes.append({"note": note, "at": now_iso()})
    task.updated_at = now_iso()
    return task

def is_overdue(task, at=None):
    if task.status in ("done","cancelled") or not task.due_at: return False
    at = at or datetime.now(timezone.utc)
    try: due = datetime.fromisoformat(task.due_at)
    except ValueError: return False
    if due.tzinfo is None: due = due.replace(tzinfo=timezone.utc)
    return due < at

def task_summary(tasks):
    by_status, by_priority, overdue = {}, {}, 0
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1
        by_priority[t.priority] = by_priority.get(t.priority, 0) + 1
        overdue += 1 if is_overdue(t) else 0
    return {"total": len(tasks), "by_status": by_status, "by_priority": by_priority, "overdue": overdue}
