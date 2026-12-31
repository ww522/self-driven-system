"""S1 目标仓储；新建与节点进度更新在同一 MySQL 事务内提交。"""
import json

import pymysql

from .database import get_conn
from . import goal_rules as rules
from .goal_models import GoalCreate, MilestoneCreate

PRIVATE_FIELDS = {"request_key", "request_payload", "request_response"}


class GoalError(Exception):
    def __init__(self, detail: str, status_code: int = 400):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


def _public(row: dict) -> dict:
    return {name: value for name, value in row.items() if name not in PRIVATE_FIELDS}


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _normalize(fields: dict, current: dict | None = None) -> dict:
    try:
        return rules.normalize_dates(fields, current)
    except ValueError as error:
        raise GoalError(str(error)) from error


def _create_fields(data) -> dict:
    fields = data.model_dump(mode="json", exclude={"milestones"})
    if "target_precision" not in data.model_fields_set and fields["target_date"]:
        fields.pop("target_precision")
    return _normalize(fields)


def _insert(conn, table: str, fields: dict) -> int:
    # table 与字段名仅来自仓储内部/已验证 DTO，值始终使用参数。
    columns = ",".join(f"`{name}`" for name in fields)
    marks = ",".join(["%s"] * len(fields))
    cursor = conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", list(fields.values()))
    return int(cursor.lastrowid)


def _update(conn, table: str, record_id: int, fields: dict) -> None:
    if fields:
        assignments = ",".join(f"`{name}`=%s" for name in fields)
        conn.execute(f"UPDATE {table} SET {assignments} WHERE id=%s", [*fields.values(), record_id])


def _goal(conn, goal_id: int, lock: bool = False) -> dict:
    suffix = " FOR UPDATE" if lock else ""
    row = conn.execute("SELECT * FROM goals WHERE id=%s" + suffix, (goal_id,)).fetchone()
    if row is None:
        raise GoalError("目标不存在", 404)
    return dict(row)


def _milestones(conn, goal_id: int, lock: bool = False) -> list[dict]:
    suffix = " FOR UPDATE" if lock else ""
    return [_public(row) for row in conn.execute(
        "SELECT * FROM goal_milestones WHERE goal_id=%s ORDER BY sort_order,id" + suffix, (goal_id,)
    ).fetchall()]


def _detail(conn, goal_id: int) -> dict:
    goal = _public(_goal(conn, goal_id))
    milestones = _milestones(conn, goal_id)
    return {**goal, "focus": bool(goal["focus"]), "milestones": milestones,
            **rules.derived(goal, milestones, rules.today())}


def _replay(row: dict, payload: str) -> dict:
    if row["request_payload"] != payload:
        raise GoalError("同一 Idempotency-Key 不能用于不同请求内容", 409)
    return json.loads(row["request_response"])


def create_goal(data: GoalCreate, request_key: str) -> dict:
    fields = _create_fields(data)
    milestones = [_create_fields(item) for item in data.milestones]
    payload = _json({**fields, "milestones": milestones})
    try:
        with get_conn() as conn:
            existing = conn.execute("SELECT * FROM goals WHERE request_key=%s", (request_key,)).fetchone()
            if existing:
                return _replay(existing, payload)
            goal_id = _insert(conn, "goals", {
                **fields, "source": "manual", "source_note": "",
                "achieved_at": rules.now() if fields["status"] == "achieved" else None,
                "request_key": request_key, "request_payload": payload,
            })
            for item in milestones:
                _insert(conn, "goal_milestones", {**item, "goal_id": goal_id, "source": "manual"})
            result = _detail(conn, goal_id)
            _update(conn, "goals", goal_id, {"request_response": _json(result)})
            return result
    except pymysql.IntegrityError as error:
        if error.args[0] != 1062:
            raise
        # 并发 INSERT 的唯一键冲突必须在回滚后新事务读取获胜请求。
        with get_conn() as conn:
            existing = conn.execute("SELECT * FROM goals WHERE request_key=%s", (request_key,)).fetchone()
            if existing is None:
                raise
            return _replay(existing, payload)


def get_goal(goal_id: int) -> dict:
    with get_conn() as conn:
        return _detail(conn, goal_id)


def list_goals(statuses: list[str] | None = None, domain: str | None = None,
               focus_only: bool = False) -> list[dict]:
    conditions, parameters = [], []
    if statuses:
        conditions.append("g.status IN (" + ",".join(["%s"] * len(statuses)) + ")")
        parameters.extend(statuses)
    else:
        conditions.append("g.status <> 'archived'")
    if domain:
        conditions.append("g.domain=%s")
        parameters.append(domain)
    if focus_only:
        conditions.append("g.focus=1")
    where = " AND ".join(conditions)
    with get_conn() as conn:
        goals = conn.execute(
            f"SELECT g.* FROM goals g WHERE {where} "
            "ORDER BY focus DESC, FIELD(status,'active','planned','paused','achieved','archived'), "
            "sort_order, last_progress_at DESC, id", parameters,
        ).fetchall()
        milestones = conn.execute(
            "SELECT m.* FROM goal_milestones m INNER JOIN goals g ON g.id=m.goal_id "
            f"WHERE {where} "
            "ORDER BY m.sort_order,m.id", parameters,
        ).fetchall()
        by_goal = {}
        for item in milestones:
            by_goal.setdefault(item["goal_id"], []).append(_public(item))
        on_date = rules.today()
        result = []
        for row in goals:
            goal = _public(row)
            items = by_goal.get(goal["id"], [])
            result.append({**goal, "focus": bool(goal["focus"]), "milestones": items,
                           **rules.derived(goal, items, on_date)})
        return result


def timeline(statuses=None, domain=None, focus_only=False) -> dict:
    goals = list_goals(statuses, domain, focus_only)
    dates = []
    for goal in goals:
        dates.extend(value for value in (goal["start_date"], goal["target_date"]) if value)
        dates.extend(item["target_date"] for item in goal["milestones"] if item["target_date"])
    return {"today": rules.today().isoformat(), "bounds": {"min": min(dates), "max": max(dates)} if dates else None,
            "focus_ids": [goal["id"] for goal in goals if goal["focus"]], "goals": goals}


def patch_goal(goal_id: int, fields: dict) -> dict:
    with get_conn() as conn:
        goal = _goal(conn, goal_id, lock=True)
        changes = _normalize(fields, goal)
        if "status" in changes and changes["status"] != goal["status"]:
            changes["achieved_at"] = rules.now() if changes["status"] == "achieved" else None
        if changes:
            _update(conn, "goals", goal_id, {**changes, "updated_at": rules.now()})
        return _detail(conn, goal_id)


def _sync_progress(conn, goal: dict, timestamp: str, advanced: bool = False) -> dict:
    value = rules.progress(_milestones(conn, goal["id"], lock=True))
    status = rules.node_driven_status(goal["status"], value)
    changes = {"updated_at": timestamp, "status": status}
    if advanced:
        changes["last_progress_at"] = timestamp
    if status != goal["status"]:
        changes["achieved_at"] = timestamp if status == "achieved" else None
    _update(conn, "goals", goal["id"], changes)
    return {"goal_id": goal["id"], "progress": value, "status": status}


def create_milestone(goal_id: int, data: MilestoneCreate, request_key: str) -> dict:
    fields = _create_fields(data)
    payload = _json(fields)
    with get_conn() as conn:
        goal = _goal(conn, goal_id, lock=True)
        existing = conn.execute(
            "SELECT * FROM goal_milestones WHERE goal_id=%s AND request_key=%s", (goal_id, request_key)
        ).fetchone()
        if existing:
            return _replay(existing, payload)
        milestone_id = _insert(conn, "goal_milestones", {
            **fields, "goal_id": goal_id, "source": "manual",
            "request_key": request_key, "request_payload": payload,
        })
        _sync_progress(conn, goal, rules.now())
        result = _public(conn.execute("SELECT * FROM goal_milestones WHERE id=%s", (milestone_id,)).fetchone())
        _update(conn, "goal_milestones", milestone_id, {"request_response": _json(result)})
        return result


def _lock_milestone_goal(conn, milestone_id: int) -> tuple[dict, dict]:
    # 所有节点写入先锁父目标，防止同时增删/完成算出互相覆盖的进度状态。
    row = conn.execute("SELECT goal_id FROM goal_milestones WHERE id=%s", (milestone_id,)).fetchone()
    if row is None:
        raise GoalError("里程碑不存在", 404)
    goal = _goal(conn, row["goal_id"], lock=True)
    # 使用当前读，等待父锁期间节点可能已被另一事务删除或更新。
    milestone = conn.execute(
        "SELECT * FROM goal_milestones WHERE id=%s FOR UPDATE", (milestone_id,)
    ).fetchone()
    if milestone is None:
        raise GoalError("里程碑不存在", 404)
    return goal, dict(milestone)


def patch_milestone(milestone_id: int, fields: dict) -> dict:
    with get_conn() as conn:
        goal, milestone = _lock_milestone_goal(conn, milestone_id)
        changes = _normalize(fields, milestone)
        changes = {name: value for name, value in changes.items() if value != milestone[name]}
        status = changes.get("status", milestone["status"])
        advanced = status == "done" and milestone["status"] != "done"
        if status != milestone["status"]:
            changes["done_at"] = rules.now() if advanced else None
        timestamp = rules.now()
        _update(conn, "goal_milestones", milestone_id, changes)
        if "status" in changes:
            summary = _sync_progress(conn, goal, timestamp, advanced)
        else:
            if changes:
                _update(conn, "goals", goal["id"], {"updated_at": timestamp})
            summary = {"goal_id": goal["id"], "status": goal["status"],
                       "progress": rules.progress(_milestones(conn, goal["id"], lock=True))}
        return {"milestone": _public({**milestone, **changes}), **summary}


def delete_milestone(milestone_id: int) -> dict:
    with get_conn() as conn:
        goal, milestone = _lock_milestone_goal(conn, milestone_id)
        conn.execute("DELETE FROM goal_milestones WHERE id=%s", (milestone_id,))
        return {"deleted_id": milestone_id, **_sync_progress(conn, goal, rules.now())}
