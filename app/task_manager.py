"""任务管理模块 - CRUD + JSON 持久化"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable

from .settings import DATA_DIR


class Task:
    """任务数据模型"""

    def __init__(self, title: str, task_id: str | None = None,
                 completed: bool = False, pomodoros: int = 0,
                 created_at: str | None = None):
        self.id = task_id or str(uuid.uuid4())[:8]
        self.title = title
        self.completed = completed
        self.pomodoros = pomodoros  # 消耗番茄数
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "pomodoros": self.pomodoros,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            title=data["title"],
            task_id=data.get("id"),
            completed=data.get("completed", False),
            pomodoros=data.get("pomodoros", 0),
            created_at=data.get("created_at"),
        )


class TaskManager:
    """任务管理器，支持添加 / 勾选 / 删除 / 编辑"""

    def __init__(self, filepath: Path | None = None,
                 on_change: Callable | None = None):
        self.filepath = filepath or (DATA_DIR / "tasks.json")
        self._tasks: list[Task] = []
        self._on_change = on_change
        self.load()

    # ── 公开接口 ──────────────────────────────────────────

    def add(self, title: str) -> Task:
        """添加新任务"""
        title = title.strip()
        if not title:
            raise ValueError("任务标题不能为空")
        task = Task(title)
        self._tasks.append(task)
        self._changed()
        return task

    def delete(self, task_id: str) -> bool:
        """删除任务"""
        for i, t in enumerate(self._tasks):
            if t.id == task_id:
                del self._tasks[i]
                self._changed()
                return True
        return False

    def toggle(self, task_id: str) -> Task | None:
        """切换任务完成状态"""
        task = self.get(task_id)
        if task:
            task.completed = not task.completed
            self._changed()
        return task

    def rename(self, task_id: str, new_title: str) -> bool:
        """重命名任务"""
        new_title = new_title.strip()
        if not new_title:
            return False
        task = self.get(task_id)
        if task:
            task.title = new_title
            self._changed()
            return True
        return False

    def add_pomodoro(self, task_id: str) -> bool:
        """为任务增加一个番茄计数"""
        task = self.get(task_id)
        if task:
            task.pomodoros += 1
            self._changed()
            return True
        return False

    def get(self, task_id: str) -> Task | None:
        """按 ID 获取任务"""
        for t in self._tasks:
            if t.id == task_id:
                return t
        return None

    def get_all(self) -> list[Task]:
        """获取所有任务（未完成的在前）"""
        return sorted(self._tasks,
                      key=lambda t: (t.completed, t.created_at or ""),
                      reverse=False)

    def get_active(self) -> list[Task]:
        """获取未完成的任务"""
        return [t for t in self._tasks if not t.completed]

    def get_current_task(self) -> Task | None:
        """获取当前正在进行（最上面未完成）的任务"""
        active = self.get_active()
        return active[0] if active else None

    # ── 持久化 ────────────────────────────────────────────

    def load(self):
        """从 JSON 加载任务"""
        if not self.filepath.exists():
            self._tasks = []
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._tasks = [Task.from_dict(item) for item in data]
        except (json.JSONDecodeError, OSError, KeyError):
            self._tasks = []

    def save(self):
        """保存任务到 JSON"""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in self._tasks],
                      f, indent=2, ensure_ascii=False)

    def _changed(self):
        """数据变更时保存并通知"""
        self.save()
        if self._on_change:
            self._on_change()
