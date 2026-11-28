from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import asyncpg
from fastapi import APIRouter, Request

from .models import Task, TodayResponse
from .tasks import RECIPIENT_ID, TASK_SELECT

router = APIRouter(tags=["today"])


def day_bounds(now: datetime, tz: ZoneInfo) -> tuple[datetime, datetime]:
    """Start and end of the local calendar day that contains `now`."""
    local_date = now.astimezone(tz).date()
    start = datetime.combine(local_date, time.min, tzinfo=tz)
    return start, start + timedelta(days=1)


def group_tasks(tasks: list[Task], now: datetime) -> dict[str, list[Task]]:
    """Split tasks into overdue / due / done. Overdue is computed, never stored."""
    groups: dict[str, list[Task]] = {"overdue": [], "due": [], "done": []}
    for task in tasks:
        if task.status == "done":
            groups["done"].append(task)
        elif task.due_at < now:
            groups["overdue"].append(task)
        else:
            groups["due"].append(task)
    return groups


async def load_today(pool: asyncpg.Pool) -> TodayResponse:
    recipient = await pool.fetchrow(
        "SELECT name, timezone FROM care_recipient WHERE id = $1", RECIPIENT_ID
    )
    tz_name = recipient["timezone"]
    tz = ZoneInfo(tz_name)
    now = datetime.now(timezone.utc)
    start, end = day_bounds(now, tz)

    #everything due today, anything from earlier days still pending, and anything completed today
    rows = await pool.fetch(
        TASK_SELECT
        + """
        WHERE t.care_recipient_id = $1
          AND ((t.due_at >= $2 AND t.due_at < $3)
               OR (t.status = 'pending' AND t.due_at < $2)
               OR (t.status = 'done' AND t.completed_at >= $2 AND t.completed_at < $3))
        ORDER BY t.due_at
        """,
        RECIPIENT_ID, start, end,
    )
    tasks = [Task(**dict(r)) for r in rows]
    return TodayResponse(
        recipient_name=recipient["name"],
        date=start.date(),
        timezone=tz_name,
        now=now,
        **group_tasks(tasks, now),
    )


@router.get("/today", response_model=TodayResponse)
async def get_today(request: Request):
    return await load_today(request.app.state.pool)