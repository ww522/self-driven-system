"""待办/想法收集池（F4）。"""
from fastapi import APIRouter, HTTPException, Query

from .. import repos
from ..models import TodoIn, TodoOut, TodoUpdate

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.get("", response_model=list[TodoOut])
def list_todos(status: str | None = Query(default=None, pattern="^(open|done)$")):
    return repos.list_todos(status)


@router.post("", response_model=TodoOut)
def create_todo(data: TodoIn):
    return repos.create_todo(data)


@router.patch("/{todo_id}", response_model=TodoOut)
def patch_todo(todo_id: int, data: TodoUpdate):
    if not repos.get_todo(todo_id):
        raise HTTPException(status_code=404, detail="待办不存在")
    fields = data.model_dump(exclude_unset=True, exclude_none=True)
    return repos.update_todo(todo_id, fields)


@router.post("/{todo_id}/complete", response_model=TodoOut)
def complete_todo(todo_id: int):
    todo = repos.complete_todo(todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="待办不存在")
    return todo
