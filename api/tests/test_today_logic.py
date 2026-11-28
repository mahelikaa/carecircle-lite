from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models import Task
from app.today import day_bounds, group_tasks

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 11, 28, 20, 0, tzinfo=IST)  #8 pm in Mum's time zone


def make_task(task_id: int, due_at: datetime, status: str = "pending") -> Task:
    done = status == "done"
    return Task(
        id=task_id,
        care_recipient_id=1,
        title=f"task {task_id}",
        category="medicine",
        due_at=due_at,
        status=status,
        completed_by=1 if done else None,
        completed_by_name="Ravi" if done else None,
        completed_at=due_at if done else None,
    )


def ids(tasks: list[Task]) -> list[int]:
    return [t.id for t in tasks]


def test_groups_overdue_due_and_done():
    tasks = [
        make_task(1, NOW - timedelta(hours=2)),  #6 pm, still pending
        make_task(2, NOW + timedelta(hours=1)),  #9 pm, still pending
        make_task(3, NOW - timedelta(hours=12), status="done"), #8 am, done
    ]
    groups = group_tasks(tasks, NOW)
    assert ids(groups["overdue"]) == [1]
    assert ids(groups["due"]) == [2]
    assert ids(groups["done"]) == [3]


def test_task_becomes_overdue_only_after_its_due_time():
    task = make_task(1, NOW)
    assert ids(group_tasks([task], NOW)["due"]) == [1]
    one_second_later = NOW + timedelta(seconds=1)
    assert ids(group_tasks([task], one_second_later)["overdue"]) == [1]


def test_done_task_past_its_due_time_is_not_overdue():
    task = make_task(1, NOW - timedelta(hours=3), status="done")
    groups = group_tasks([task], NOW)
    assert groups["overdue"] == []
    assert ids(groups["done"]) == [1]


def test_day_bounds_follow_the_recipients_timezone():
    #20:00 UTC on 28 Nov is already 01:30 on 29 Nov in India.
    now_utc = datetime(2026, 11, 28, 20, 0, tzinfo=timezone.utc)
    start, end = day_bounds(now_utc, IST)
    assert start == datetime(2026, 11, 29, 0, 0, tzinfo=IST)
    assert end == datetime(2026, 11, 30, 0, 0, tzinfo=IST)