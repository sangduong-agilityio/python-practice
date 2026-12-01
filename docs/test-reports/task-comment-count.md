# Test report: Epic E5 Comment count on tasks

Epic: [docs/epics/task-comment-count.md](../epics/task-comment-count.md) · Date: 2026-12-01

## By code

```
140 passed, 3 warnings
```

New tests in this epic: 8 (132 before the epic, 140 after)

| File | Tests | Covers |
|------|-------|--------|
| `tests/test_task_comment_count_repository.py` | 3 | zero / visible only / all deleted / 60 comments per task, single task, the list runs the same number of SQL statements for 1 or 6 tasks (no N+1) |
| `tests/test_task_comment_count_api.py` | 5 | new task is 0, list and detail, every write endpoint that returns a task (PUT, status, assign, add tag, remove tag), count follows new and deleted comments, value in a request body is ignored |

While building the first sub-PR the suite caught a real problem: attaching a tag returned a
task whose `comment_count` had been expired by the flush, and reading it raised
`MissingGreenlet`. The column property now uses `expire_on_flush=False` (a task change never
changes its comments).

## By hand on the running API

`uvicorn app.main:app --port 8015` on a fresh SQLite database, one registered user, one project.

| # | Scenario | Request | Expected | Actual | Result |
|---|----------|---------|----------|--------|--------|
| 1 | New task | `POST /projects/{id}/tasks` | 0 | 0 | ✅ |
| 2 | After 5 comments, detail | `GET /tasks/{id}` | 5 | 5 | ✅ |
| 3 | After deleting 2, list (busy task) | `GET /projects/{id}/tasks` | 3 | 3 | ✅ |
| 4 | Same list (quiet task) | `GET /projects/{id}/tasks` | 0 | 0 | ✅ |
| 5 | Rename the task | `PUT /tasks/{id}` | 3 | 3 | ✅ |
| 6 | Change status | `PATCH /tasks/{id}/status` | 3 | 3 | ✅ |
| 7 | Attach a tag | `POST /tasks/{id}/tags/{tag}` | 3 | 3 | ✅ |
| 8 | Detach the tag | `DELETE /tasks/{id}/tags/{tag}` | 3 | 3 | ✅ |
| 9 | `comment_count` sent in the body is ignored | `POST /projects/{id}/tasks` | 0 | 0 | ✅ |
| 10 | Matches the comments endpoint `total` | `GET /tasks/{id}/comments` | 3 | 3 | ✅ |

## Accepted with a reason

- The by-hand run used SQLite: Docker Desktop was not running, so the planned PostgreSQL check
  (and the E3 Vietnamese case-folding check) moves to the next session.
