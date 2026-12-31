"""目标与里程碑真实 API；无 AI 或原型数据入口。"""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query

from .. import goal_repo
from ..goal_models import (
    DeletedMilestone, Domain, GoalCreate, GoalOut, GoalPatch, GoalStatus,
    MilestoneCreate, MilestoneOut, MilestonePatch, MilestoneResult, Timeline,
)

router = APIRouter(prefix="/api/goals", tags=["goals"])
RequestKey = Annotated[UUID, Header(alias="Idempotency-Key")]
Statuses = Annotated[list[GoalStatus] | None, Query()]


@router.get("", response_model=list[GoalOut])
def list_goals(status: Statuses = None, domain: Domain | None = None, focus_only: bool = False):
    return goal_repo.list_goals(status, domain, focus_only)


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(data: GoalCreate, request_key: RequestKey):
    return goal_repo.create_goal(data, str(request_key))


@router.get("/timeline", response_model=Timeline)
def timeline(status: Statuses = None, domain: Domain | None = None, focus_only: bool = False):
    return goal_repo.timeline(status, domain, focus_only)


@router.post("/milestones/{milestone_id}/complete", response_model=MilestoneResult)
def complete_milestone(milestone_id: int):
    return goal_repo.patch_milestone(milestone_id, {"status": "done"})


@router.patch("/milestones/{milestone_id}", response_model=MilestoneResult)
def patch_milestone(milestone_id: int, data: MilestonePatch):
    return goal_repo.patch_milestone(milestone_id, data.model_dump(mode="json", exclude_unset=True))


@router.delete("/milestones/{milestone_id}", response_model=DeletedMilestone)
def delete_milestone(milestone_id: int):
    return goal_repo.delete_milestone(milestone_id)


@router.get("/{goal_id}", response_model=GoalOut)
def get_goal(goal_id: int):
    return goal_repo.get_goal(goal_id)


@router.patch("/{goal_id}", response_model=GoalOut)
def patch_goal(goal_id: int, data: GoalPatch):
    return goal_repo.patch_goal(goal_id, data.model_dump(mode="json", exclude_unset=True))


@router.delete("/{goal_id}", response_model=GoalOut)
def archive_goal(goal_id: int):
    return goal_repo.patch_goal(goal_id, {"status": "archived"})


@router.post("/{goal_id}/milestones", response_model=MilestoneOut, status_code=201)
def create_milestone(goal_id: int, data: MilestoneCreate, request_key: RequestKey):
    return goal_repo.create_milestone(goal_id, data, str(request_key))
