from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone

from backend.app.schemas import Task, ToolTrace


class InMemoryTaskStore:
    def __init__(self) -> None:
        self._tasks: OrderedDict[str, Task] = OrderedDict()

    def add_completed(self, task_id: str, title: str, summary: str, traces: list[ToolTrace]) -> Task:
        now = datetime.now(timezone.utc)
        task = Task(
            id=task_id,
            title=title,
            status="completed",
            created_at=now,
            updated_at=now,
            summary=summary,
            tool_traces=traces,
        )
        self._tasks[task_id] = task
        while len(self._tasks) > 50:
            self._tasks.popitem(last=False)
        return task

    def list(self) -> list[Task]:
        return list(reversed(self._tasks.values()))


task_store = InMemoryTaskStore()
