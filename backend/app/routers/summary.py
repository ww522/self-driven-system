"""今日概览（F5）：今日完成数 + 高优待办数 + 最近 7 天记录。"""
from fastapi import APIRouter

from .. import repos
from ..models import Summary

router = APIRouter(prefix="/api/summary", tags=["summary"])


@router.get("", response_model=Summary)
def get_summary():
    return repos.summary()
