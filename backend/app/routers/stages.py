"""L2 当前阶段：获取当前生效 / 新建（每 1~2 周阶段性更新）。"""
from fastapi import APIRouter, HTTPException

from ..models import StageIn, StageOut
from .. import repos

router = APIRouter(prefix="/api/stages", tags=["stages"])


@router.get("/current", response_model=StageOut)
def current_stage():
    stage = repos.get_active_stage()
    if not stage:
        raise HTTPException(status_code=404, detail="尚未填写当前阶段")
    return stage


@router.post("", response_model=StageOut)
def create_stage(data: StageIn):
    return repos.create_stage(data)
