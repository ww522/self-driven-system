"""步骤完成（F3 打卡）。"""
from fastapi import APIRouter, HTTPException

from .. import repos
from ..models import StepOut

router = APIRouter(prefix="/api/steps", tags=["steps"])


@router.post("/{step_id}/complete", response_model=StepOut)
def complete_step(step_id: int):
    step = repos.complete_step(step_id)
    if not step:
        raise HTTPException(status_code=404, detail="步骤不存在")
    return step
