import asyncio
import json
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from .models import Task, TodayResponse
from .tasks import RECIPIENT_ID
from .today import load_today

router = APIRouter(tags=["assistant"])

WORD_DELAY_SECONDS = 0.04

INTENTS = {
    "overdue": ("miss", "overdue", "late", "forgot"),
    "done": ("who", "done", "did", "gave", "finished", "completed"),
    "left": ("left", "next", "remaining", "still", "pending", "to do", "todo"),
}


def detect_intent(question: str) -> str:
    q = question.lower()
    for intent, keywords in INTENTS.items():
        if any(word in q for word in keywords):
            return intent
    return "summary"


def clock(moment: datetime, tz: ZoneInfo) -> str:
    local = moment.astimezone(tz)
    hour = local.hour % 12 or 12
    minutes = f":{local.minute:02d}" if local.minute else ""
    return f"{hour}{minutes} {'am' if local.hour < 12 else 'pm'}"


def due_label(moment: datetime, tz: ZoneInfo, today: date) -> str:
    local = moment.astimezone(tz)
    if local.date() == today:
        return clock(moment, tz)
    return f"{local.day} {local:%b}, {clock(moment, tz)}"


def task_list(tasks: list[Task], tz: ZoneInfo, today: date) -> str:
    return ", ".join(f"{t.title} ({due_label(t.due_at, tz, today)})" for t in tasks)


def build_answer(question: str, today: TodayResponse) -> str:
    tz = ZoneInfo(today.timezone)
    overdue = (
        f"Overdue: {task_list(today.overdue, tz, today.date)}."
        if today.overdue
        else "Nothing is overdue."
    )
    due = (
        f"Still to do today: {task_list(today.due, tz, today.date)}."
        if today.due
        else "Nothing else is due today."
    )
    done = (
        "Done: "
        + "; ".join(
            f"{t.completed_by_name} did {t.title} at {clock(t.completed_at, tz)}"
            for t in today.done
        )
        + "."
        if today.done
        else "Nothing has been marked done yet today."
    )

    intent = detect_intent(question)
    if intent == "overdue":
        return overdue
    if intent == "done":
        return done
    if intent == "left":
        return f"{overdue} {due}"
    return f"Here is {today.recipient_name}'s day so far. {overdue} {due} {done}"


def sse(data: dict, event: str | None = None) -> str:
    prefix = f"event: {event}\n" if event else ""
    return f"{prefix}data: {json.dumps(data)}\n\n"


@router.get("/assistant/stream")
async def ask_about_today(
    request: Request, question: str = Query(min_length=1, max_length=300)
):
    pool = request.app.state.pool
    started = time.perf_counter()
    today = await load_today(pool)
    answer = build_answer(question, today)

    async def events():
        words = answer.split(" ")
        for i, word in enumerate(words):
            text = word if i == len(words) - 1 else word + " "
            yield sse({"text": text})
            await asyncio.sleep(WORD_DELAY_SECONDS)

        latency_ms = round((time.perf_counter() - started) * 1000)
        await pool.execute(
            """
            INSERT INTO ai_interaction
                (care_recipient_id, question, context, answer, latency_ms)
            VALUES ($1, $2, $3, $4, $5)
            """,
            RECIPIENT_ID,
            question,
            today.model_dump_json(),
            answer,
            latency_ms,
        )
        yield sse({"latency_ms": latency_ms}, event="done")

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
