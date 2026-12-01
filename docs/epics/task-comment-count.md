# Epic E5: Comment count on tasks

Branch: `epic/task-comment-count` · Workflow: [docs/workflow.md](../workflow.md) ·
Test report: [docs/test-reports/task-comment-count.md](../test-reports/task-comment-count.md)

## Goal

The task list shows which tasks are being discussed: every task in an API response carries
`comment_count`, the number of comments people can see on it. This was left out of scope in E1.

## Scope

- `comment_count` on every task response (`TaskOut`): the task list, a single task, and every
  endpoint that returns a task (create, update, status, assign, tags).
- Counts only visible comments (soft-deleted ones are excluded).
- Tests and a test report.

## Out of scope

- Sorting or filtering by comment count.
- Counts of other things (tags, attachments).
- Real-time updates.

## Decisions

- **One query, no N+1:** the count is a correlated subquery mapped on the `Task` model
  (`column_property`), so the list endpoint still runs one SELECT for the tasks no matter how
  many tasks or comments there are.
- **Read-only and always present:** `comment_count` is `0` when a task has no comments; it is
  never accepted in request bodies.
- **Soft-deleted comments don't count,** matching what `GET /tasks/{id}/comments` returns in
  `total`.
- **Correct after writes:** the count is loaded with the task and kept across flushes
  (`expire_on_flush=False`). Changing a task (title, status, assignee, tags) never changes
  its comments, so the loaded value stays right, and re-reading an expired value in async
  code would fail with `MissingGreenlet`. (Corrected after the whole-epic review: this line
  first said endpoints reload the task.)

## Sub-PRs

- [x] `feat/task-comment-count/model`: `Task.comment_count` column property and `TaskOut` field,
  repository tests (zero, counts visible only, per task, one query for a list)
- [x] `test/task-comment-count/api`: API tests across the endpoints that return tasks, edge
  values (no comments, all deleted, many comments), and the test report
