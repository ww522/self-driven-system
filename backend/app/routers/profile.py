"""L1 个人基本情况：获取 / 保存。"""
from fastapi import APIRouter, HTTPException

from ..models import ProfileIn, ProfileOut
from .. import repos

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def get_profile():
    profile = repos.get_profile()
    if not profile:
        raise HTTPException(status_code=404, detail="尚未填写个人基本情况")
    return profile


@router.put("", response_model=ProfileOut)
def save_profile(data: ProfileIn):
    return repos.upsert_profile(data)
