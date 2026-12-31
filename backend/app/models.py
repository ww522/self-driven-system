"""Pydantic 模型：请求/响应契约（对应前端技术架构文档第 4 节 API 定义）。"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

# ---------- 分类与枚举 ----------

Category = Literal["生活琐事", "个人发展", "健康", "关系", "其他"]
Priority = Literal["高", "中", "低"]
EnergyLevel = Literal["高", "中", "低"]
AvailableTime = Literal["30分钟内", "1-2小时", "半天"]


# ---------- L1 / L2 ----------

class ProfileIn(BaseModel):
    personality: list[str] = Field(default_factory=list)
    education: str = ""
    skills: list[str] = Field(default_factory=list)
    routine: str = ""
    interests: list[str] = Field(default_factory=list)
    living_context: str = ""
    health_note: str = ""
    extra_note: str = ""


class ProfileOut(ProfileIn):
    id: int
    created_at: str
    updated_at: str


class StageIn(BaseModel):
    stage_type: str = ""
    stage_description: str = ""
    directions: list[str] = Field(default_factory=list)
    challenges: str = ""
    weekly_goal: str = ""
    extra_note: str = ""


class StageOut(StageIn):
    id: int
    created_at: str
    active: bool


# ---------- 建议（F2 / F3） ----------

class SuggestionRequest(BaseModel):
    """L3 实时状态：选择器与自由提问均非必填，但至少提交其一。"""
    energy_level: Optional[EnergyLevel] = None
    available_time: Optional[AvailableTime] = None
    mood: Optional[str] = None
    user_input: str = ""


class TimeSlot(BaseModel):
    """时间段规划的一格（用户提供明确起止时间时输出）。"""
    start: str = Field(description="开始时间，24 小时制，如 21:30")
    end: str = Field(description="结束时间，24 小时制，如 22:00")
    action: str = Field(description="这个时间段做什么")
    minutes: int = Field(ge=1, le=180, description="该段预计分钟数")


class SuggestionItem(BaseModel):
    action: str = Field(description="做什么，必须具体可立即执行")
    category: Category = Field(description="属于哪类")
    estimated_minutes: int = Field(ge=1, le=480, description="预计耗时（分钟）")
    priority: Priority = Field(description="优先级，为什么现在做")
    reason: str = Field(description="为什么建议这件事")
    fit_reason: str = Field(description="为什么匹配现在的你")
    source_todo_id: int | None = Field(default=None, description="若建议直接来自待办池，填写对应待办 ID，否则为 null")
    time_slots: list[TimeSlot] = Field(
        default_factory=list,
        description="时间段规划：仅当用户提供明确起止时间时填充，否则空数组",
    )


class Suggestion(BaseModel):
    primary: SuggestionItem
    alternatives: list[SuggestionItem] = Field(default_factory=list)
    not_recommend: Optional[str] = None


class StepItem(BaseModel):
    title: str
    done_when: str
    minutes: int


class StepsOutput(BaseModel):
    steps: list[StepItem]


class ChooseIn(BaseModel):
    """用户选定/反馈。action：选定的 action 文本；feedback：“换个建议”原因。"""
    action: Optional[str] = None
    feedback: Optional[str] = None


# ---------- 待办池 ----------

class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    note: str = ""
    category: Category = "其他"
    priority: Priority = "中"
    estimated_minutes: Optional[int] = Field(default=None, ge=1, le=1440)


class TodoUpdate(BaseModel):
    title: Optional[str] = None
    note: Optional[str] = None
    category: Optional[Category] = None
    priority: Optional[Priority] = None
    estimated_minutes: Optional[int] = None


class TodoOut(TodoIn):
    id: int
    created_at: str
    completed_at: str
    status: Literal["open", "done"]


# ---------- 步骤 / 完成记录 ----------

class StepOut(BaseModel):
    id: int
    session_id: int
    action_title: str = ""
    title: str
    done_when: str
    minutes: int
    status: Literal["pending", "done", "skipped"]


class StepsListResponse(BaseModel):
    steps: list[StepOut]


class CompletionIn(BaseModel):
    session_id: Optional[int] = None
    action_title: str = Field(min_length=1)
    category: Category = "其他"
    source_todo_id: int | None = None


class CompletionOut(CompletionIn):
    id: int
    created_at: str


# ---------- 概览 ----------

class DayRecord(BaseModel):
    date: str
    count: int


class Summary(BaseModel):
    today_count: int
    high_priority_open: int
    recent_days: list[DayRecord]


# ---------- AI 追溯日志 ----------

class AiCallListItem(BaseModel):
    id: int
    session_id: int | None
    created_at: str
    call_type: Literal["suggestion", "steps"]
    model: str
    prompt_tokens: int
    completion_tokens: int
    fallback_reason: str
    user_input: str           # 关联会话的提问
    energy_level: str = ""    # 提问时的状态：精力/时间/情绪
    available_time: str = ""
    mood: str = ""
    response_raw: str         # AI 原始返回（JSON / 兜底标记）


class AiCallDetail(AiCallListItem):
    prompt_text: str          # 完整提示词全文
    messages_json: str        # [{role, content}]
    chosen_action: str        # 用户最终选择
    feedback: str             # “换个建议”原因
    steps: list[StepOut] = []  # 关联的步骤拆解
