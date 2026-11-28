from fastapi import APIRouter, HTTPException, Request, status

from .models import Task, TaskComplete, TaskCreate, TaskUpdate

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

@router.patch("/{task_id}", response_model=Task)
async def update_task(task_id: int, body: TaskUpdate, request: Request):
    pool = request.app.state.pool
    updated_id = await pool.fetchval(
        """
        UPDATE task SET
            title      = COALESCE($2, title),
            category   = COALESCE($3, category),
            due_at     = COALESCE($4, due_at),
            updated_at = now()
        WHERE id = $1 AND care_recipient_id = $5
        RETURNING id
        """,
        task_id, body.title, body.category, body.due_at, RECIPIENT_ID,
    )
    if updated_id is None:
        raise HTTPException(status_code=404, detail="Task not found")
    row = await pool.fetchrow(TASK_SELECT + " WHERE t.id = $1", task_id)
    return Task(**dict(row))

@router.post("/{task_id}/complete", response_model=Task)
async def complete_task(task_id: int, body: TaskComplete, request: Request):
    pool = request.app.state.pool
    async with pool.acquire() as conn:
        is_member = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM family_member WHERE id = $1 AND care_recipient_id = $2)",
            body.completed_by, RECIPIENT_ID,
        )
        if not is_member:
            raise HTTPException(status_code=422, detail="Unknown family member")

        completed_id = await conn.fetchval(
            """
            UPDATE task SET
                status       = 'done',
                completed_by = $2,
                completed_at = now(),
                updated_at   = now()
            WHERE id = $1 AND care_recipient_id = $3 AND status = 'pending'
            RETURNING id
            """,
            task_id, body.completed_by, RECIPIENT_ID,
        )
        row = await conn.fetchrow(
            TASK_SELECT + " WHERE t.id = $1 AND t.care_recipient_id = $2",
            task_id, RECIPIENT_ID,
        )

    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if completed_id is None:
        raise HTTPException(
            status_code=409, detail=f"Already done by {row['completed_by_name']}"
        )
    return Task(**dict(row))