"""
tests/test_task_comment_count_api.py
------------------------------------
comment_count on every endpoint that returns a task
(epic E5, sub-PR test/task-comment-count/api).
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_comments import make_user
from tests.test_tasks import create_project, create_task


@pytest.fixture
async def task_with_comments(client: AsyncClient, auth_headers: dict) -> dict:
    """A task with three comments, one of them deleted: comment_count should be 2."""
    project = await create_project(client, auth_headers, title="Counts")
    task = await create_task(client, auth_headers, project["id"], title="Discussed")
    url = f"/api/v1/tasks/{task['id']}/comments"
    ids = []
    for text in ("one", "two", "three"):
        r = await client.post(url, json={"content": text}, headers=auth_headers)
        assert r.status_code == 201
        ids.append(r.json()["id"])
    r = await client.delete(f"/api/v1/comments/{ids[2]}", headers=auth_headers)
    assert r.status_code == 204
    return {"project": project, "task": task}


async def test_new_task_has_zero(client: AsyncClient, auth_headers: dict) -> None:
    project = await create_project(client, auth_headers)
    task = await create_task(client, auth_headers, project["id"])
    assert task["comment_count"] == 0


async def test_list_and_detail_show_visible_count(
    client: AsyncClient, auth_headers: dict, task_with_comments
) -> None:
    pid, tid = task_with_comments["project"]["id"], task_with_comments["task"]["id"]
    listed = await client.get(f"/api/v1/projects/{pid}/tasks", headers=auth_headers)
    assert [t["comment_count"] for t in listed.json() if t["id"] == tid] == [2]
    detail = await client.get(f"/api/v1/tasks/{tid}", headers=auth_headers)
    assert detail.json()["comment_count"] == 2


async def test_write_endpoints_return_the_count(
    client: AsyncClient,
    auth_headers: dict,
    task_with_comments,
    db_session: AsyncSession,
) -> None:
    tid = task_with_comments["task"]["id"]
    base = f"/api/v1/tasks/{tid}"
    assignee, _ = await make_user(db_session, "count_assignee")
    tag = (
        await client.post(
            "/api/v1/tags", json={"name": "counted"}, headers=auth_headers
        )
    ).json()

    responses = {
        "PUT": await client.put(base, json={"title": "Renamed"}, headers=auth_headers),
        "status": await client.patch(
            f"{base}/status", json={"status": "in_progress"}, headers=auth_headers
        ),
        "assign": await client.patch(
            f"{base}/assign", json={"assignee_id": assignee.id}, headers=auth_headers
        ),
        "add tag": await client.post(f"{base}/tags/{tag['id']}", headers=auth_headers),
        "remove tag": await client.delete(
            f"{base}/tags/{tag['id']}", headers=auth_headers
        ),
    }
    for name, r in responses.items():
        assert r.status_code == 200, (name, r.text)
        assert r.json()["comment_count"] == 2, name


async def test_count_follows_new_and_deleted_comments(
    client: AsyncClient, auth_headers: dict, task_with_comments
) -> None:
    tid = task_with_comments["task"]["id"]
    url = f"/api/v1/tasks/{tid}/comments"
    new = await client.post(url, json={"content": "four"}, headers=auth_headers)
    detail = await client.get(f"/api/v1/tasks/{tid}", headers=auth_headers)
    assert detail.json()["comment_count"] == 3

    await client.delete(f"/api/v1/comments/{new.json()['id']}", headers=auth_headers)
    detail = await client.get(f"/api/v1/tasks/{tid}", headers=auth_headers)
    assert detail.json()["comment_count"] == 2


async def test_comment_count_in_request_body_is_ignored(
    client: AsyncClient, auth_headers: dict
) -> None:
    project = await create_project(client, auth_headers)
    r = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        json={"title": "Sneaky", "comment_count": 99},
        headers=auth_headers,
    )
    assert r.status_code == 201
    assert r.json()["comment_count"] == 0
