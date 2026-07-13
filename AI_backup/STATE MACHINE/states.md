# Engineering Workflow States

## NEW

Task created.

Nothing analyzed.

Allowed next:

ANALYZE

---

## ANALYZE

Understand the request.

Identify modules.

Estimate complexity.

Allowed next:

PLAN

BACKLOG

---

## PLAN

Architect creates design.

No implementation.

Allowed next:

IMPLEMENT

---

## IMPLEMENT

Assigned engineers work.

Allowed next:

REVIEW

---

## REVIEW

Principal engineer reviews.

If failed

↓

IMPLEMENT

If passed

↓

TEST

---

## TEST

QA verifies.

If failed

↓

IMPLEMENT

If passed

↓

DOCUMENT

---

## DOCUMENT

Update documentation.

Allowed next

MERGE

---

## MERGE

Verify checklist.

Allowed next

DONE

---

## DONE

Archive task.

Update reports.

Close sprint.