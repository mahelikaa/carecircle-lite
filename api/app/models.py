from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

Category = Literal["medicine", "appointment", "call", "other"]
Status = Literal["pending", "done"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: Category = "other"
    due_at: AwareDatetime


class Task(BaseModel):
    id: int
    care_recipient_id: int
    title: str
    category: Category
    due_at: datetime
    status: Status
    completed_by: int | None
    completed_by_name: str | None
    completed_at: datetime | None
class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: Category | None = None
    due_at: AwareDatetime | None = None

class TaskComplete(BaseModel):
    completed_by: int

class TodayResponse(BaseModel):
    recipient_name: str
    date: date
    timezone: str
    now: datetime
    overdue: list[Task]
    due: list[Task]
    done: list[Task]


class FamilyMember(BaseModel):
    id: int
    name: str