from fastapi import APIRouter, Request

from .models import FamilyMember
from .tasks import RECIPIENT_ID

router = APIRouter(tags=["family"])


@router.get("/family", response_model=list[FamilyMember])
async def list_family(request: Request):
    rows = await request.app.state.pool.fetch(
        "SELECT id, name FROM family_member WHERE care_recipient_id = $1 ORDER BY id",
        RECIPIENT_ID,
    )
    return [FamilyMember(**dict(r)) for r in rows]
