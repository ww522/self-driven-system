"""AI 服务层：LangChain 1.x + DeepSeek 集成（详见 docs/LangChain学习笔记.md）。

核心：with_structured_output(Pydantic) 自动校验 + 失败重试，返回结构化对象。
"""
import logging
from datetime import datetime

from langchain.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from .config import settings
from .models import Suggestion, SuggestionRequest, StepsOutput
from .prompts import (
    build_steps_system_prompt,
    build_suggestion_system_prompt,
    render_l1,
    render_l2,
    render_recent_feedback,
    render_todos,
)

logger = logging.getLogger(__name__)


class AINotConfiguredError(Exception):
    """DeepSeek API key 未配置（占位值）时的错误。"""


def _get_model() -> ChatOpenAI:
    if not settings.ai_configured:
        raise AINotConfiguredError(
            "DeepSeek API Key 未配置：请将 backend/.env.example 复制为 backend/.env "
            "并填入 DEEPSEEK_API_KEY（在 https://platform.deepseek.com/api_keys 申请）。"
        )
    return ChatOpenAI(
        model=settings.deepseek_model,
        base_url=settings.deepseek_base_url,
        api_key=settings.deepseek_api_key,
        temperature=0.3,
        timeout=60,
        max_tokens=2000,
        max_retries=2,
        # DeepSeek v4 思考模式不支持 tool_choice，需顶层 thinking 关闭（chat_template_kwargs 无效）
        extra_body={"thinking": {"type": "disabled"}},
    )


def _l3_text(req: SuggestionRequest) -> str:
    """把 L3 实时状态渲染成用户消息文本（缺省部分不出现，避免误导 AI）。"""
    parts = []
    if req.energy_level:
        parts.append(f"精力：{req.energy_level}")
    if req.available_time:
        parts.append(f"可用时间：{req.available_time}")
    if req.mood:
        parts.append(f"此刻补充：{req.mood}")
    if req.user_input.strip():
        parts.append(f"我的想法：{req.user_input.strip()}")
    if not parts:
        parts.append("（没有额外状态，直接根据你的信息给出建议）")
    return "；".join(parts)


def _build_messages(system: str, human: str) -> list[dict]:
    """结构化消息（用于追溯日志的分段展示）。"""
    return [
        {"role": "system", "content": system},
        {"role": "human", "content": human},
    ]


def _prompt_text(messages: list[dict]) -> str:
    """把消息渲染成完整提示词全文（用于追溯日志直接阅读）。"""
    return "\n\n".join(f"【{m['role'].upper()}】\n{m['content']}" for m in messages)


def _message_dicts(messages: list) -> list[dict]:
    """把实际发送给模型的消息完整保留到追溯日志。"""
    result = []
    for message in messages:
        role = {
            SystemMessage: "system",
            HumanMessage: "human",
            AIMessage: "ai",
        }.get(type(message), "unknown")
        result.append({"role": role, "content": str(message.content)})
    return result


def generate_suggestion(
    profile: dict | None,
    stage: dict | None,
    todos: list[dict],
    recent_feedback: list[dict],
    req: SuggestionRequest,
    history: list[dict] | None = None,
) -> tuple[Suggestion, dict, str, list[dict]]:
    """F2 建议生成。history 为该会话此前的多轮对话（全部历史）。

    返回 (建议对象, token用量, 完整提示词, 结构化消息)。
    """
    system = build_suggestion_system_prompt(
        render_l1(profile),
        render_l2(stage),
        render_todos(todos),
        render_recent_feedback(recent_feedback),
    )
    now = datetime.now()
    weekday = "一二三四五六日"[now.weekday()]
    human = (
        f"我此刻的状态：{_l3_text(req)}\n\n"
        f"（现在 {now:%H:%M}，今天 {now:%Y-%m-%d}，星期{weekday}）\n\n"
        "请给我一个建议（严格遵循约束输出 JSON）。"
    )
    # 多轮：把历史（每轮 = 我的消息 + AI 当时的主建议）作为消息序列传给模型
    lang_msgs: list = [SystemMessage(system)]
    for h in history or []:
        if h.get("human_text"):
            lang_msgs.append(HumanMessage(h["human_text"]))
        if h.get("ai_action"):
            lang_msgs.append(AIMessage(content=f"我当时的建议：{h['ai_action']}"))
    lang_msgs.append(HumanMessage(human))
    messages = _message_dicts(lang_msgs)
    model = _get_model()
    # DeepSeek 不支持 response_format=json_schema，须走 function calling（function_calling）
    # include_raw=True：同时拿到解析结果与底层 AIMessage（含 usage_metadata）
    structured = model.with_structured_output(
        Suggestion, method="function_calling", include_raw=True
    )
    out = structured.invoke(lang_msgs)
    resp = out["parsed"]
    raw = out["raw"]
    usage = dict(raw.usage_metadata or {}) if hasattr(raw, "usage_metadata") else {}
    return resp, usage, _prompt_text(messages), messages


def generate_steps(
    profile: dict | None,
    stage: dict | None,
    todos: list[dict],
    l3_text: str,
    action: str,
) -> tuple[StepsOutput, dict, str, list[dict]]:
    """F3 步骤拆解（用户主动触发）。带 L2/待办/L3 上下文。

    返回 (步骤, token用量, 完整提示词, 结构化消息)。
    """
    system = build_steps_system_prompt(
        render_l1(profile), render_l2(stage), render_todos(todos), l3_text
    )
    human = f"我要做的事：{action}\n\n请拆成微步骤（严格遵循约束输出 JSON）。"
    messages = _build_messages(system, human)
    model = _get_model()
    # DeepSeek 不支持 response_format=json_schema，须走 function calling（function_calling）
    # include_raw=True：同时拿到解析结果与底层 AIMessage（含 usage_metadata）
    structured = model.with_structured_output(
        StepsOutput, method="function_calling", include_raw=True
    )
    out = structured.invoke([SystemMessage(system), HumanMessage(human)])
    resp = out["parsed"]
    raw = out["raw"]
    usage = dict(raw.usage_metadata or {}) if hasattr(raw, "usage_metadata") else {}
    return resp, usage, _prompt_text(messages), messages
