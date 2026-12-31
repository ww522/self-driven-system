"""日期和派生进度规则；不依赖数据库或 AI。"""
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone

SHANGHAI = timezone(timedelta(hours=8))


def today() -> date:
    return datetime.now(SHANGHAI).date()


def now() -> str:
    return datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S")


def normalize_dates(fields: dict, current: dict | None = None) -> dict:
    """只返回传入字段及规范化日期；PATCH 其余字段维持原值。"""
    result = dict(fields)
    previous = current or {}
    if "target_date" in result or "target_precision" in result or current is None:
        target = result.get("target_date", previous.get("target_date"))
        precision = result.get("target_precision", previous.get("target_precision", "none"))
        if "target_date" in result and "target_precision" not in result:
            precision = "none" if target is None else ("day" if precision == "none" else precision)
        if precision == "none":
            target = None
        elif target is None:
            raise ValueError("指定日期精度时必须提供目标日期")
        else:
            target = date.fromisoformat(str(target))
            month = ((target.month - 1) // 3 + 1) * 3 if precision == "quarter" else target.month
            if precision in {"month", "quarter"}:
                target = date(target.year, month, monthrange(target.year, month)[1])
        result.update(target_date=target.isoformat() if target else None, target_precision=precision)
    for name in ("start_date", "target_date"):
        if isinstance(result.get(name), date):
            result[name] = result[name].isoformat()
    start = result.get("start_date", previous.get("start_date"))
    end = result.get("target_date", previous.get("target_date"))
    if start and end and str(start) > str(end):
        raise ValueError("目标日期不能早于开始日期")
    return result


def progress(milestones: list[dict]) -> dict:
    total = sum(item["status"] != "skipped" for item in milestones)
    done = sum(item["status"] == "done" for item in milestones)
    return {"done": done, "total": total, "ratio": done / total if total else 0.0}


def derived(goal: dict, milestones: list[dict], on_date: date) -> dict:
    result = progress(milestones)
    time_ratio = None
    start, end = goal["start_date"], goal["target_date"]
    if start and end and end > start:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        time_ratio = min(1.0, max(0.0, (on_date - first).days / (last - first).days))
    pace = None
    label = None
    if goal["status"] == "active" and result["total"] and time_ratio is not None:
        pace = result["ratio"] - time_ratio
        if pace > 0.1:
            label = "快于计划"
        elif pace >= -0.1:
            label = "按计划走"
        elif pace >= -0.25:
            label = "略慢于计划"
        else:
            label = "慢于计划"
    return {"progress": result, "time_ratio": time_ratio, "pace": pace, "pace_label": label}


def node_driven_status(status: str, value: dict) -> str:
    if status in {"paused", "archived"}:
        return status
    if value["total"] and value["done"] == value["total"]:
        return "achieved"
    return "active" if status == "achieved" else status
