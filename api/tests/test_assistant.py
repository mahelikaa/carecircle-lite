import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app import assistant
from app.assistant import build_answer, detect_intent
from app.models import Task, TodayResponse

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 11, 28, 21, 0, tzinfo=IST)


def make_task(task_id, title, due_at, done_by=None, done_at=None) -> Task:
    return Task(
        id=task_id,
        care_recipient_id=1,
        title=title,
        category="medicine",
        due_at=due_at,
        status="done" if done_by else "pending",
        completed_by=1 if done_by else None,
        completed_by_name=done_by,
        completed_at=done_at,
    )


TODAY = TodayResponse(
    recipient_name="Mum",
    date=date(2026, 11, 28),
    timezone="Asia/Kolkata",
    now=NOW,
    overdue=[make_task(1, "BP tablet", NOW - timedelta(hours=1))],
    due=[make_task(2, "Call Dr Mehta", NOW + timedelta(hours=1, minutes=30))],
    done=[
        make_task(
            3, "Morning tablet", NOW - timedelta(hours=12),
            done_by="Ravi", done_at=NOW - timedelta(hours=11, minutes=55),
        )
    ],
)


def test_detect_intent_from_keywords():
    assert detect_intent("Did Mum miss anything?") == "overdue"
    assert detect_intent("Who gave the morning tablet?") == "done"
    assert detect_intent("What's left for tonight?") == "left"
    assert detect_intent("How is today going?") == "summary"


def test_answer_names_the_overdue_task_and_who_did_what():
    answer = build_answer("How is today going?", TODAY)
    assert "Mum's day" in answer
    assert "Overdue: BP tablet (8 pm)" in answer
    assert "Call Dr Mehta (10:30 pm)" in answer
    assert "Ravi did Morning tablet at 9:05 am" in answer


def test_answer_gives_the_date_for_a_task_carried_over_from_yesterday():
    yesterday_evening = datetime(2026, 11, 27, 22, 47, tzinfo=IST)
    today = TODAY.model_copy(
        update={"overdue": [make_task(4, "Eye drops", yesterday_evening)]}
    )
    answer = build_answer("Did Mum miss anything?", today)
    assert answer == "Overdue: Eye drops (27 Nov, 10:47 pm)."


async def test_stream_sends_the_answer_and_logs_the_interaction(client, pool, monkeypatch):
    monkeypatch.setattr(assistant, "WORD_DELAY_SECONDS", 0)
    due_at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    await client.post("/tasks", json={"title": "BP tablet", "due_at": due_at})

    response = await client.get(
        "/assistant/stream", params={"question": "Did Mum miss anything?"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    words = [
        json.loads(line.removeprefix("data: "))["text"]
        for line in response.text.splitlines()
        if line.startswith("data: ") and '"text"' in line
    ]
    streamed = "".join(words)
    assert len(words) > 1
    assert "BP tablet" in streamed
    assert "event: done" in response.text

    row = await pool.fetchrow("SELECT * FROM ai_interaction")
    assert row["question"] == "Did Mum miss anything?"
    assert row["answer"] == streamed
    assert row["latency_ms"] >= 0
    context = json.loads(row["context"])
    assert [t["title"] for t in context["overdue"]] == ["BP tablet"]
