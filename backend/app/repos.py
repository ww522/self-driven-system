"""数据访问层：各表的 CRUD（供路由使用）。"""
import json

from .database import get_conn, today_str
from .models import StageIn, ProfileIn, TodoIn


# ---------- L1 个人基本情况 ----------

def get_profile() -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM user_profiles ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return _decode_json_fields(dict(row), ("personality", "skills", "interests")) if row else None


def upsert_profile(data: ProfileIn) -> dict:
    payload = data.model_dump()
    for key in ("personality", "skills", "interests"):
        # 入库前按顺序去重（防止多次录入累积重复标签）
        payload[key] = json.dumps(list(dict.fromkeys(payload[key])), ensure_ascii=False)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM user_profiles ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row:
            sets = ", ".join(f"{k} = %s" for k in payload)
            conn.execute(
                f"UPDATE user_profiles SET {sets}, updated_at = NOW() WHERE id = %s",
                (*payload.values(), row["id"]),
            )
            profile_id = row["id"]
        else:
            cols = ", ".join(payload)
            marks = ", ".join("%s" for _ in payload)
            cur = conn.execute(
                f"INSERT INTO user_profiles ({cols}) VALUES ({marks})", tuple(payload.values())
            )
            profile_id = cur.lastrowid
        out = conn.execute("SELECT * FROM user_profiles WHERE id = %s", (profile_id,)).fetchone()
    return _decode_json_fields(dict(out), ("personality", "skills", "interests"))


# ---------- L2 当前阶段 ----------

def get_active_stage() -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM life_stages WHERE active = 1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return _decode_json_fields(dict(row), ("directions",)) if row else None


def create_stage(data: StageIn) -> dict:
    payload = data.model_dump()
    payload["directions"] = json.dumps(payload["directions"], ensure_ascii=False)
    payload["active"] = 1
    with get_conn() as conn:
        conn.execute("UPDATE life_stages SET active = 0")
        cols = ", ".join(payload)
        marks = ", ".join("%s" for _ in payload)
        cur = conn.execute(
            f"INSERT INTO life_stages ({cols}) VALUES ({marks})", tuple(payload.values())
        )
        out = conn.execute(
            "SELECT * FROM life_stages WHERE id = %s", (cur.lastrowid,)
        ).fetchone()
    return _decode_json_fields(dict(out), ("directions",))


# ---------- 待办池 ----------

def list_todos(status: str | None = None) -> list[dict]:
    with get_conn() as conn:
        sql = "SELECT * FROM todo_items"
        params: tuple = ()
        if status:
            sql += " WHERE status = %s"
            params = (status,)
        sql += " ORDER BY CASE priority WHEN '高' THEN 0 WHEN '中' THEN 1 ELSE 2 END, id DESC"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def get_todo(todo_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM todo_items WHERE id = %s", (todo_id,)).fetchone()
        return dict(row) if row else None


def create_todo(data: TodoIn) -> dict:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO todo_items (title, note, category, priority, estimated_minutes, status)
               VALUES (%s, %s, %s, %s, %s, 'open')""",
            (data.title, data.note, data.category, data.priority, data.estimated_minutes),
        )
        out = conn.execute("SELECT * FROM todo_items WHERE id = %s", (cur.lastrowid,)).fetchone()
    return dict(out)


def update_todo(todo_id: int, fields: dict) -> dict | None:
    if not fields:
        return get_todo(todo_id)
    sets = ", ".join(f"{k} = %s" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE todo_items SET {sets} WHERE id = %s", (*fields.values(), todo_id))
        row = conn.execute("SELECT * FROM todo_items WHERE id = %s", (todo_id,)).fetchone()
        return dict(row) if row else None


def complete_todo(todo_id: int) -> dict | None:
    return update_todo(todo_id, {"status": "done", "completed_at": today_str()})


# ---------- 会话 / 步骤 / 完成记录 ----------

def create_session(
    energy: str, available: str, mood: str, user_input: str,
    ai_raw: str, prompt_tokens: int, completion_tokens: int,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO sessions
               (energy_level, available_time, mood, user_input, ai_response_raw, prompt_tokens, completion_tokens)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (energy, available, mood, user_input, ai_raw, prompt_tokens, completion_tokens),
        )
        return int(cur.lastrowid)


def get_session(session_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = %s", (session_id,)).fetchone()
        return dict(row) if row else None


def set_chosen_action(session_id: int, action: str | None, feedback: str | None) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET chosen_action = %s, feedback = %s WHERE id = %s",
            (action or "", feedback or "", session_id),
        )


def recent_feedback(limit: int = 2) -> list[dict]:
    """最近用户的选择/跳过反馈（含 chosen_action 或 feedback 的会话，倒序）。"""
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT chosen_action, feedback, created_at FROM sessions
               WHERE chosen_action != '' OR feedback != ''
               ORDER BY id DESC LIMIT %s""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_session_history(session_id: int) -> list[dict]:
    """重建某个会话的多轮对话历史（按时间正序）。

    每轮返回 {human_text: 用户当时的消息, ai_action: AI 主建议}，
    供追问时作为历史消息传给模型（全部历史）。
    """
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT messages_json, response_raw FROM ai_calls
               WHERE session_id = %s AND call_type = 'suggestion'
               ORDER BY id""",
            (session_id,),
        ).fetchall()
    out: list[dict] = []
    for r in rows:
        human_text = ""
        try:
            for m in json.loads(r["messages_json"] or "[]"):
                if m.get("role") == "human":
                    human_text = m.get("content", "")
                    break
        except json.JSONDecodeError:
            pass
        ai_action = ""
        try:
            resp = json.loads(r["response_raw"] or "{}")
            if isinstance(resp, dict) and resp.get("primary"):
                ai_action = resp["primary"].get("action", "")
        except json.JSONDecodeError:
            pass
        out.append({"human_text": human_text, "ai_action": ai_action})
    return out


def replace_steps(session_id: int, action_title: str, steps: list[dict]) -> None:
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM steps WHERE session_id = %s AND action_title = %s",
            (session_id, action_title),
        )
        for s in steps:
            conn.execute(
                "INSERT INTO steps (session_id, action_title, title, done_when, minutes, status) "
                "VALUES (%s, %s, %s, %s, %s, 'pending')",
                (session_id, action_title, s["title"], s["done_when"], s["minutes"]),
            )


def list_steps(session_id: int, action_title: str | None = None) -> list[dict]:
    with get_conn() as conn:
        if action_title is None:
            rows = conn.execute(
                "SELECT id, session_id, COALESCE(action_title, '') AS action_title, created_at, "
                "title, done_when, minutes, status FROM steps WHERE session_id = %s ORDER BY id",
                (session_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, session_id, COALESCE(action_title, '') AS action_title, created_at, "
                "title, done_when, minutes, status FROM steps "
                "WHERE session_id = %s AND action_title = %s ORDER BY id",
                (session_id, action_title),
            ).fetchall()
        return [dict(r) for r in rows]


def complete_step(step_id: int) -> dict | None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE steps SET status = 'done' WHERE id = %s AND status != 'done'", (step_id,)
        )
        row = conn.execute("SELECT * FROM steps WHERE id = %s", (step_id,)).fetchone()
        return dict(row) if row else None


def create_completion(
    session_id: int | None, action_title: str, category: str, source_todo_id: int | None = None
) -> dict:
    with get_conn() as conn:
        if session_id is not None:
            existing = conn.execute(
                "SELECT * FROM completions WHERE session_id = %s AND action_title = %s "
                "ORDER BY id LIMIT 1",
                (session_id, action_title),
            ).fetchone()
            if existing:
                return dict(existing)
        cur = conn.execute(
            "INSERT INTO completions (session_id, action_title, category) VALUES (%s, %s, %s)",
            (session_id, action_title, category),
        )
        if source_todo_id is not None:
            conn.execute(
                "UPDATE todo_items SET status = 'done', completed_at = %s "
                "WHERE id = %s AND status = 'open'",
                (today_str(), source_todo_id),
            )
        out = conn.execute(
            "SELECT * FROM completions WHERE id = %s", (cur.lastrowid,)
        ).fetchone()
    return dict(out)


# ---------- AI 追溯日志 ----------

def create_ai_call(
    session_id: int | None, call_type: str, prompt_text: str, messages_json: str,
    response_raw: str, model: str, prompt_tokens: int, completion_tokens: int,
    fallback_reason: str = "",
) -> int:
    """记录一次 AI 调用（F2/F3 全记录）。"""
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO ai_calls
               (session_id, call_type, prompt_text, messages_json, response_raw,
                model, prompt_tokens, completion_tokens, fallback_reason)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (session_id, call_type, prompt_text, messages_json, response_raw,
             model, prompt_tokens, completion_tokens, fallback_reason),
        )
        return int(cur.lastrowid)


def list_ai_calls(limit: int = 50, offset: int = 0) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT c.*, COALESCE(s.user_input, '') AS user_input,
                      COALESCE(s.energy_level, '') AS energy_level,
                      COALESCE(s.available_time, '') AS available_time,
                      COALESCE(s.mood, '') AS mood
               FROM ai_calls c LEFT JOIN sessions s ON s.id = c.session_id
               ORDER BY c.id DESC LIMIT %s OFFSET %s""",
            (limit, offset),
        ).fetchall()
        return [_with_current_ai_input(dict(r)) for r in rows]


def get_ai_call(call_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            """SELECT c.*,
                      COALESCE(s.user_input, '') AS user_input,
                      COALESCE(s.energy_level, '') AS energy_level,
                      COALESCE(s.available_time, '') AS available_time,
                      COALESCE(s.mood, '') AS mood,
                      COALESCE(s.chosen_action, '') AS chosen_action,
                      COALESCE(s.feedback, '') AS feedback
               FROM ai_calls c LEFT JOIN sessions s ON s.id = c.session_id
               WHERE c.id = %s""",
            (call_id,),
        ).fetchone()
        return _with_current_ai_input(dict(row)) if row else None


def _with_current_ai_input(row: dict) -> dict:
    """日志展示使用本轮消息中的输入，避免追问显示成首轮问题。"""
    try:
        messages = json.loads(row.get("messages_json") or "[]")
    except json.JSONDecodeError:
        messages = []
    human = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "human"), None)
    if human:
        row["user_input"] = human
    return row


# ---------- 概览 ----------

def summary() -> dict:
    today = today_str()
    with get_conn() as conn:
        today_count = conn.execute(
            "SELECT COUNT(*) FROM completions WHERE DATE(created_at) = %s", (today,)
        ).fetchone()[0]
        high_open = conn.execute(
            "SELECT COUNT(*) FROM todo_items WHERE status = 'open' AND priority = '高'"
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT DATE(created_at) AS d, COUNT(*) AS c FROM completions "
            "WHERE DATE(created_at) >= DATE_SUB(CURDATE(), INTERVAL 6 DAY) "
            "GROUP BY DATE(created_at)"
        ).fetchall()
    counts = {r["d"]: r["c"] for r in rows}
    from datetime import date, timedelta

    recent = []
    for i in range(6, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        recent.append({"date": d, "count": counts.get(d, 0)})
    return {"today_count": today_count, "high_priority_open": high_open, "recent_days": recent}


# ---------- 工具 ----------

def _decode_json_fields(row: dict, fields: tuple[str, ...]) -> dict:
    for f in fields:
        val = row.get(f)
        if isinstance(val, str):
            try:
                row[f] = json.loads(val)
            except json.JSONDecodeError:
                row[f] = []
    return row
