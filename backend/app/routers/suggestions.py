"""F2/F3 核心：建议生成、步骤拆解、选定反馈。"""
import json

from fastapi import APIRouter, HTTPException

from .. import ai_service, repos
from ..config import settings
from ..models import (
    ChooseIn,
    Suggestion,
    SuggestionItem,
    SuggestionRequest,
    StepOut,
    StepsListResponse,
    StepsOutput,
)

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


def _fallback_suggestion(req: SuggestionRequest) -> Suggestion:
    """AI 不可用/失败时的兜底：从待办池高优事项手动挑一件（开放问题 #3）。"""
    todos = [t for t in repos.list_todos("open") if t["priority"] == "高"]
    if todos:
        t = todos[0]
        return Suggestion(
            primary=SuggestionItem(
                action=t["title"],
                category=t["category"],
                source_todo_id=t["id"],
                estimated_minutes=t["estimated_minutes"] or 30,
                priority="高",
                reason="这条高优事项在你的待办池里躺了很久，现在做它是最有积累的选择。",
                fit_reason="AI 暂不可用，已按待办池优先级为你兜底选择。",
            ),
            alternatives=[],
            not_recommend="当前为兜底模式：AI 服务未配置或调用失败，建议稍后重试获取更贴合的建议。",
        )
    return Suggestion(
        primary=SuggestionItem(
            action="在待办池里随手记下三件此刻想到的事",
            category="其他",
            source_todo_id=None,
            estimated_minutes=5,
            priority="中",
            reason="现在没有可执行的待办，先把脑内杂事倾倒出来，本身就是一种减压。",
            fit_reason="AI 暂不可用时的兜底建议，5 分钟内即可完成。",
        ),
        alternatives=[],
        not_recommend="当前为兜底模式：AI 服务未配置或调用失败。",
    )


@router.post("")
def create_suggestion(req: SuggestionRequest, session_id: int | None = None):
    """生成唯一主建议 + 备选（事情层，不含步骤）。返回 { ...建议字段, session_id }。

    session_id 非空时为「追问」：沿用该会话的多轮历史（全部轮次）作为上下文，
    且不新建会话，新建议仍归属原 session。
    """
    if not req.user_input.strip() and not req.energy_level and not req.available_time:
        raise HTTPException(status_code=422, detail="请至少提供提问文本或选择此刻状态")

    profile = repos.get_profile()
    stage = repos.get_active_stage()
    todos = repos.list_todos("open")
    history = repos.get_session_history(session_id) if session_id else []

    try:
        suggestion, usage, prompt_text, messages = ai_service.generate_suggestion(
            profile, stage, todos, repos.recent_feedback(2), req, history
        )
        ai_raw = suggestion.model_dump_json(ensure_ascii=False)
        prompt_tokens = int(usage.get("input_tokens", 0) or 0)
        completion_tokens = int(usage.get("output_tokens", 0) or 0)
        fallback_reason = ""
    except ai_service.AINotConfiguredError as e:
        suggestion = _fallback_suggestion(req)
        ai_raw = json.dumps({"fallback": "ai_not_configured", "message": str(e)}, ensure_ascii=False)
        prompt_text, messages, fallback_reason = "", [], f"AI 未配置：{e}"
        prompt_tokens = completion_tokens = 0
    except Exception as e:  # 网络/限流等
        suggestion = _fallback_suggestion(req)
        ai_raw = json.dumps({"fallback": "ai_error", "message": str(e)}, ensure_ascii=False)
        prompt_text, messages, fallback_reason = "", [], f"AI 调用失败：{e}"
        prompt_tokens = completion_tokens = 0

    if session_id is None:
        session_id = repos.create_session(
            energy=req.energy_level or "",
            available=req.available_time or "",
            mood=req.mood or "",
            user_input=req.user_input,
            ai_raw=ai_raw,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
    repos.create_ai_call(
        session_id=session_id, call_type="suggestion",
        prompt_text=prompt_text, messages_json=json.dumps(messages, ensure_ascii=False),
        response_raw=ai_raw, model=settings.deepseek_model,
        prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
        fallback_reason=fallback_reason,
    )
    data = json.loads(suggestion.model_dump_json(ensure_ascii=False))
    data["session_id"] = session_id
    return data


@router.post("/{session_id}/choose")
def choose(session_id: int, body: ChooseIn):
    """记录用户最终选择 / “换个建议”的反馈。"""
    if not repos.get_session(session_id):
        raise HTTPException(status_code=404, detail="会话不存在")
    repos.set_chosen_action(session_id, body.action, body.feedback)
    return {"ok": True}


@router.post("/{session_id}/steps", response_model=StepsListResponse)
def create_steps(session_id: int, action: str = "", regenerate: bool = False):
    """F3 步骤拆解（用户主动触发）。action 为空时用 session 已选动作。"""
    session = repos.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    target = action.strip() or (session["chosen_action"] or "").strip()
    if not target:
        raise HTTPException(status_code=422, detail="缺少要拆解的 action")
    existing = repos.list_steps(session_id, target)
    if existing and not regenerate:
        return {"steps": existing}

    prompt_tokens = completion_tokens = 0
    profile = repos.get_profile()
    stage = repos.get_active_stage()
    todos = repos.list_todos("open")
    # 从该会话还原用户当时的 L3 状态，保证拆解匹配
    l3_parts = []
    if session.get("energy_level"):
        l3_parts.append(f"精力：{session['energy_level']}")
    if session.get("available_time"):
        l3_parts.append(f"可用时间：{session['available_time']}")
    if session.get("mood"):
        l3_parts.append(f"此刻补充：{session['mood']}")
    l3_text = "；".join(l3_parts)

    try:
        steps_out, usage, prompt_text, messages = ai_service.generate_steps(
            profile, stage, todos, l3_text, target
        )
        fallback_reason = ""
        prompt_tokens = int(usage.get("input_tokens", 0) or 0)
        completion_tokens = int(usage.get("output_tokens", 0) or 0)
    except ai_service.AINotConfiguredError as e:
        steps_out = StepsOutput(
            steps=[
                {"title": f"先做「{target}」的第一步：把材料/工具准备好",
                 "done_when": "材料与工具已就位", "minutes": 5},
                {"title": "开始做第一小步", "done_when": "第一步完成", "minutes": 10},
            ]
        )
        prompt_text, messages, fallback_reason = "", [], f"AI 未配置：{e}"
    except Exception as e:
        steps_out = StepsOutput(
            steps=[
                {"title": f"开始做「{target}」", "done_when": "已经动起来", "minutes": 10},
            ]
        )
        prompt_text, messages, fallback_reason = "", [], f"AI 调用失败：{e}"
    repos.replace_steps(session_id, target, [s.model_dump() for s in steps_out.steps])
    steps = repos.list_steps(session_id, target)
    repos.create_ai_call(
        session_id=session_id, call_type="steps",
        prompt_text=prompt_text, messages_json=json.dumps(messages, ensure_ascii=False),
        response_raw=json.dumps([s.model_dump() for s in steps_out.steps], ensure_ascii=False),
        model=settings.deepseek_model,
        prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
        fallback_reason=fallback_reason,
    )
    return {"steps": steps}


@router.get("/{session_id}/steps", response_model=list[StepOut])
def get_steps(session_id: int, action: str | None = None):
    return repos.list_steps(session_id, action.strip() if action else None)
