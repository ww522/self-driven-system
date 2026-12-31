"""完成记录（F5）。"""
from fastapi import APIRouter

from .. import repos
from ..models import CompletionIn, CompletionOut

router = APIRouter(prefix="/api/completions", tags=["completions"])


@router.post("", response_model=CompletionOut)
def create_completion(data: CompletionIn):
    return repos.create_completion(
        data.session_id, data.action_title, data.category, data.source_todo_id
    )
