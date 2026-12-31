"""AI 追溯日志：展示每次提问的完整流程（提问/完整提示词/AI 回答）。"""
from fastapi import APIRouter, HTTPException

from .. import repos
from ..models import AiCallDetail, AiCallListItem

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=list[AiCallListItem])
def list_logs(limit: int = 50, offset: int = 0):
    """日志列表（按时间倒序）。limit 上限 200。"""
    return repos.list_ai_calls(limit=min(max(limit, 1), 200), offset=max(offset, 0))


@router.get("/{call_id}", response_model=AiCallDetail)
def get_log(call_id: int):
    """单条日志详情：完整提示词 + AI 回答 + 会话的选择/步骤。"""
    row = repos.get_ai_call(call_id)
    if not row:
        raise HTTPException(status_code=404, detail="日志不存在")
    row["steps"] = repos.list_steps(row["session_id"]) if row.get("session_id") else []
    return row
