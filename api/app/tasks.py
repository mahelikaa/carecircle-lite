from fastapi import APIRouter, Request, status

from .models import Task, TaskCreate

router = APIRouter(prefix="/tasks", tags=["tasks"])

RECIPIENT_ID = 1

TASK_SELECT = """
    SELECT t.id, t.care_recipient_id, t.title, t.category, t.due_at, t.status,
           t.completed_by, f.name AS completed_by_name, t.completed_at
    FROM task t
    LEFT JOIN family_member f ON f.id = t.completed_by
"""


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
async def create_task(body: TaskCreate, request: Request):
    pool = request.app.state.pool
    task_id = await pool.fetchval(
        """
        INSERT INTO task (care_recipient_id, title, category, due_at)
        VALUES ($1, $2, $3, $4)
        RETURNING id
        """,
        RECIPIENT_ID, body.title, body.category, body.due_at,
    )
    row = await pool.fetchrow(TASK_SELECT + " WHERE t.id = $1", task_id)
    return Task(**dict(row))


@router.get("", response_model=list[Task])
async def list_tasks(request: Request):
    rows = await request.app.state.pool.fetch(
        TASK_SELECT + " WHERE t.care_recipient_id = $1 ORDER BY t.due_at",
        RECIPIENT_ID,
    )
    return [Task(**dict(r)) for r in rows]