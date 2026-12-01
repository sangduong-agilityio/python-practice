"""
tests/test_task_comment_count_repository.py
-------------------------------------------
Task.comment_count (epic E5, sub-PR feat/task-comment-count/model).
"""

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.task import Task
from app.models.task_comment import TaskComment
from app.models.user import User
from app.repositories.task_repository import TaskRepository
from tests.conftest import test_engine


@pytest.fixture
async def project_id(db_session: AsyncSession, test_user: User) -> int:
    project = Project(title="Counts", owner_id=test_user.id)
    db_session.add(project)
    await db_session.flush()
    return project.id


async def add_task(db_session, project_id, title, comments=0, deleted=0) -> Task:
    task = Task(title=title, project_id=project_id)
    db_session.add(task)
    await db_session.flush()
    for n in range(comments + deleted):
        db_session.add(
            TaskComment(task_id=task.id, content=f"c{n}", is_deleted=n >= comments)
        )
    await db_session.flush()
    return task


async def counts(db_session, project_id) -> dict[str, int]:
    tasks = await TaskRepository(db_session).list_by_project(project_id, limit=100)
    return {t.title: t.comment_count for t in tasks}


async def test_counts_visible_comments_per_task(db_session, project_id) -> None:
    await add_task(db_session, project_id, "none")
    await add_task(db_session, project_id, "two", comments=2)
    await add_task(
        db_session, project_id, "one visible, two deleted", comments=1, deleted=2
    )
    await add_task(db_session, project_id, "all deleted", deleted=3)
    await add_task(db_session, project_id, "many", comments=60)

    assert await counts(db_session, project_id) == {
        "none": 0,
        "two": 2,
        "one visible, two deleted": 1,
        "all deleted": 0,
        "many": 60,
    }


async def test_single_task_has_its_count(db_session, project_id) -> None:
    task = await add_task(db_session, project_id, "single", comments=3, deleted=1)
    db_session.expunge_all()
    loaded = await TaskRepository(db_session).get_by_id(task.id)
    assert loaded.comment_count == 3


async def test_list_query_count_does_not_grow_with_tasks(
    db_session, project_id
) -> None:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        statements.append(statement)

    await add_task(db_session, project_id, "first", comments=1)
    event.listen(test_engine.sync_engine, "before_cursor_execute", record)
    try:
        await counts(db_session, project_id)
        with_one_task = len(statements)
        for n in range(5):
            await add_task(db_session, project_id, f"more {n}", comments=n)
        statements.clear()
        await counts(db_session, project_id)
        with_six_tasks = len(statements)
    finally:
        event.remove(test_engine.sync_engine, "before_cursor_execute", record)

    assert with_six_tasks == with_one_task
