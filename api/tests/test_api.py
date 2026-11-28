import asyncio
from datetime import datetime, timedelta, timezone


async def create_task(client, title: str, due_at: datetime) -> int:
    response = await client.post(
        "/tasks",
        json={"title": title, "category": "medicine", "due_at": due_at.isoformat()},
    )
    assert response.status_code == 201
    return response.json()["id"]


async def test_only_one_of_many_simultaneous_completions_wins(client, pool):
    task_id = await create_task(
        client, "8 pm BP tablet", datetime.now(timezone.utc) + timedelta(hours=1)
    )

    # Ten taps at once, alternating Ravi (1) and Priya (2).
    responses = await asyncio.gather(
        *[
            client.post(f"/tasks/{task_id}/complete", json={"completed_by": 1 + i % 2})
            for i in range(10)
        ]
    )

    codes = sorted(r.status_code for r in responses)
    assert codes == [200] + [409] * 9
    winner = next(r for r in responses if r.status_code == 200).json()["completed_by"]
    row = await pool.fetchrow(
        "SELECT status, completed_by FROM task WHERE id = $1", task_id
    )
    assert row["status"] == "done"
    assert row["completed_by"] == winner


async def test_today_carries_yesterdays_missed_task_as_overdue(client, pool):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    missed = await create_task(client, "missed tablet", yesterday)
    finished = await create_task(client, "finished tablet", yesterday)
    response = await client.post(f"/tasks/{finished}/complete", json={"completed_by": 1})
    assert response.status_code == 200
    await pool.execute(
        "UPDATE task SET completed_at = $1 WHERE id = $2", yesterday, finished
    )

    today = (await client.get("/today")).json()
    overdue_ids = [t["id"] for t in today["overdue"]]
    shown_ids = overdue_ids + [t["id"] for t in today["due"] + today["done"]]
    assert missed in overdue_ids
    assert finished not in shown_ids  # done yesterday: not part of today


async def test_yesterdays_task_completed_today_moves_to_done(client):
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    late = await create_task(client, "eye drops", yesterday)
    response = await client.post(f"/tasks/{late}/complete", json={"completed_by": 2})
    assert response.status_code == 200

    today = (await client.get("/today")).json()
    assert late not in [t["id"] for t in today["overdue"]]
    done = {t["id"]: t["completed_by_name"] for t in today["done"]}
    assert done[late] == "Priya"


async def test_rejects_due_time_without_timezone(client):
    response = await client.post(
        "/tasks", json={"title": "BP tablet", "due_at": "2026-11-28T20:00"}
    )
    assert response.status_code == 422