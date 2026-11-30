# Epic E4: Review follow-ups

Branch: `epic/review-follow-ups` · Workflow: [docs/workflow.md](../workflow.md) ·
Test report: [docs/test-reports/review-follow-ups.md](../test-reports/review-follow-ups.md)

## Goal

Clear the low findings that the whole-epic reviews of E1-E3 left as follow-ups, and write
down what the first three epics taught about the workflow, so the next epic starts cleaner.

## Scope

1. **E1, comment access:** an author who has lost access to the task (no longer the assignee,
   not the project owner) can no longer edit or delete their old comments.
2. **E1, tests:** editing a comment moves `updated_at`; deleting a task deletes its comments.
3. **E2, error order:** a user who does not own the project gets 403 for the task list even
   when their filters are invalid (today they get 422, which tells them the project exists
   and how the filters are checked).
4. **E2/E3, deprecation:** use `HTTP_422_UNPROCESSABLE_CONTENT` instead of the deprecated
   `HTTP_422_UNPROCESSABLE_ENTITY`.
5. **E3, search length:** the 100-character limit on `q` applies after trimming spaces; the
   E3 plan's decision says what the code really does (`lower() LIKE`, not `ILIKE`).
6. **Workflow retro:** lessons from E1-E3 in `docs/workflow.md`.

## Out of scope

- The Vietnamese case-folding check on PostgreSQL (needs a PostgreSQL instance; noted in the
  E3 report).
- New features.

## Decisions

- **Access for edit/delete:** the author must still pass the read rule (project owner or
  assignee) to edit or delete; the project owner can still delete any comment. Losing access
  to a task means losing write access to your comments on it.
- **Foreign keys in tests:** turn on `PRAGMA foreign_keys=ON` for the SQLite test engine so
  `ON DELETE CASCADE` behaves like PostgreSQL. If an existing test relied on FKs being off,
  fix that test, not the pragma.
- **Error order:** check that the project exists and is the caller's before validating the
  list filters: 404, then 403, then 422.
- **One fix per sub-PR,** each with a test that fails first (`fix-ticket` skill), except the
  constant rename and the docs, which change no behaviour.

## Sub-PRs

- [x] `fix/review-follow-ups/comment-access`: items 1 and 2
- [x] `fix/review-follow-ups/list-error-order`: item 3
- [x] `chore/review-follow-ups/422-constant`: item 4
- [x] `fix/review-follow-ups/search-length`: item 5
- [x] `docs/review-follow-ups/retro`: item 6 and the test report
