# Test report: Epic E4 Review follow-ups

Epic: [docs/epics/review-follow-ups.md](../epics/review-follow-ups.md) · Branch tip: `346bed1` (all four code sub-PRs stacked) · Date: 2026-11-30

## By code

```
132 passed, 3 warnings
```

The two FastAPI deprecation warnings about `HTTP_422_UNPROCESSABLE_ENTITY` are gone; the
remaining three are Alembic's `path_separator` notice from `tests/test_migrations.py`.

New tests in this epic: 8 (124 before the epic, 132 after)

| File | Tests | Covers |
|------|-------|--------|
| `tests/test_comment_edit_delete.py` | 3 | unassigned author loses edit/delete, edit moves `updated_at`, deleting a task deletes its comments |
| `tests/test_task_due_date_filters_api.py` | 4 | non-owner gets 403 with a reversed range / bad status / bad priority, missing project gets 404 with a bad status |
| `tests/test_task_search_api.py` | 1 | a 100-character search padded with spaces is accepted |

The test engine now turns on SQLite foreign keys; no existing test depended on them being off.

## By hand on the running API

`uvicorn app.main:app --port 8014` on a fresh SQLite database; project owner, assignee and
another user registered and logged in through the API.

| # | Scenario | Request | Expected | Actual | Result |
|---|----------|---------|----------|--------|--------|
| 1 | Assignee edits own comment while assigned | `PATCH /comments/{id}` | 200 | 200 | ✅ |
| 2 | Same author after being unassigned: edit | `PATCH /comments/{id}` | 403 | 403 | ✅ |
| 3 | Same author after being unassigned: delete | `DELETE /comments/{id}` | 403 | 403 | ✅ |
| 4 | Project owner deletes that comment | `DELETE /comments/{id}` | 204 | 204 | ✅ |
| 5 | Non-owner, reversed date range | `GET /projects/{id}/tasks?due_after=2026-12-05&due_before=2026-12-01` | 403 | 403 | ✅ |
| 6 | Non-owner, invalid status | `GET /projects/{id}/tasks?status=nope` | 403 | 403 | ✅ |
| 7 | Owner, invalid status | `GET /projects/{id}/tasks?status=nope` | 422 | 422 | ✅ |
| 8 | Missing project, invalid status | `GET /projects/999999/tasks?status=nope` | 404 | 404 | ✅ |
| 9 | 100-character search padded with spaces | `GET …/tasks?q=   <100 x>   ` | 200 | 200 | ✅ |
| 10 | 101-character search | `GET …/tasks?q=<101 x>` | 422 | 422 | ✅ |
| 11 | Delete the task, then list its comments | `DELETE /tasks/{id}`, `GET /tasks/{id}/comments` | 404 | 404 | ✅ |

## Accepted with a reason

- **Row 11 on SQLite left two orphan comment rows** in the database file: the app's own engine
  does not turn on SQLite foreign keys (only the test engine does since this epic). The API
  hides them (the task is gone, so its comments answer 404), and on PostgreSQL the
  `ON DELETE CASCADE` removes them. Turning on foreign keys for SQLite in `app/db/session.py`
  is a small follow-up if SQLite is ever used outside tests.
- The PostgreSQL check for Vietnamese case folding (E3) is still open; see the lessons in
  `docs/workflow.md`, section 11.
