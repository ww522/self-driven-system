"""S1 目标 DTO；数值进度、AI 盘点及待办关联留到后续阶段。"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Domain = Literal["健康", "财务", "职业", "关系", "成长", "生活"]
GoalType = Literal["milestone", "rhythm"]
Precision = Literal["day", "month", "quarter", "none"]
GoalStatus = Literal["planned", "active", "achieved", "paused", "archived"]
MilestoneStatus = Literal["pending", "done", "skipped"]


class GoalInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MilestoneCreate(GoalInput):
    title: str = Field(min_length=1, max_length=160)
    done_when: str = ""
    note: str = ""
    target_date: date | None = None
    target_precision: Precision = "none"
    sort_order: int = 0


class GoalCreate(GoalInput):
    title: str = Field(min_length=1, max_length=120)
    domain: Domain = "成长"
    goal_type: GoalType = "milestone"
    why: str = ""
    start_date: date | None = None
    target_date: date | None = None
    target_precision: Precision = "none"
    progress_mode: Literal["milestone"] = "milestone"
    status: GoalStatus = "planned"
    focus: bool = False
    sort_order: int = 0
    milestones: list[MilestoneCreate] = Field(default_factory=list)


class PartialInput(GoalInput):
    @model_validator(mode="after")
    def reject_null_values(self):
        for name in self.model_fields_set:
            if getattr(self, name) is None and name not in {"start_date", "target_date"}:
                raise ValueError(f"{name} 不允许为 null")
        return self


class GoalPatch(PartialInput):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    domain: Domain | None = None
    goal_type: GoalType | None = None
    why: str | None = None
    start_date: date | None = None
    target_date: date | None = None
    target_precision: Precision | None = None
    status: GoalStatus | None = None
    focus: bool | None = None
    sort_order: int | None = None


class MilestonePatch(PartialInput):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    done_when: str | None = None
    note: str | None = None
    target_date: date | None = None
    target_precision: Precision | None = None
    sort_order: int | None = None
    status: MilestoneStatus | None = None


class Progress(BaseModel):
    done: int
    total: int
    ratio: float


class MilestoneOut(BaseModel):
    id: int
    goal_id: int
    created_at: str
    title: str
    done_when: str
    note: str
    target_date: date | None
    target_precision: Precision
    status: MilestoneStatus
    done_at: str | None
    sort_order: int
    source: str


class GoalOut(BaseModel):
    id: int
    created_at: str
    updated_at: str
    title: str
    domain: Domain
    goal_type: GoalType
    why: str
    start_date: date | None
    target_date: date | None
    target_precision: Precision
    progress_mode: Literal["milestone"]
    status: GoalStatus
    focus: bool
    sort_order: int
    source: str
    source_note: str
    last_progress_at: str | None
    achieved_at: str | None
    milestones: list[MilestoneOut]
    progress: Progress
    time_ratio: float | None
    pace: float | None
    pace_label: str | None


class MilestoneResult(BaseModel):
    milestone: MilestoneOut
    goal_id: int
    progress: Progress
    status: GoalStatus


class DeletedMilestone(BaseModel):
    deleted_id: int
    goal_id: int
    progress: Progress
    status: GoalStatus


class Bounds(BaseModel):
    min: date
    max: date


class Timeline(BaseModel):
    today: date
    bounds: Bounds | None
    focus_ids: list[int]
    goals: list[GoalOut]
