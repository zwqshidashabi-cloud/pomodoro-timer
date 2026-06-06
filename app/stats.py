"""统计模块 - 记录每日番茄完成情况"""

import json
from collections import defaultdict
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Callable

from .settings import DATA_DIR


class Stats:
    """统计追踪器

    数据结构:
    {
        "2024-01-15": {
            "pomodoros": 5,
            "focus_minutes": 125
        },
        ...
    }
    """

    def __init__(self, filepath: Path | None = None,
                 on_change: Callable | None = None):
        self.filepath = filepath or (DATA_DIR / "stats.json")
        self._data: dict[str, dict] = {}
        self._on_change = on_change
        self.load()

    # ── 公开接口 ──────────────────────────────────────────

    def record_pomodoro(self, minutes: int, day: date | None = None):
        """记录完成一个番茄"""
        day_str = (day or date.today()).isoformat()
        if day_str not in self._data:
            self._data[day_str] = {"pomodoros": 0, "focus_minutes": 0}
        self._data[day_str]["pomodoros"] += 1
        self._data[day_str]["focus_minutes"] += minutes
        self._changed()

    def get_today(self) -> dict:
        """获取今日统计"""
        return self._data.get(date.today().isoformat(),
                              {"pomodoros": 0, "focus_minutes": 0})

    def get_week(self) -> dict:
        """获取本周累计统计"""
        today = date.today()
        # 周一为每周第一天
        monday = today - timedelta(days=today.weekday())
        total = {"pomodoros": 0, "focus_minutes": 0}
        for i in range(7):
            d = (monday + timedelta(days=i)).isoformat()
            if d in self._data:
                total["pomodoros"] += self._data[d]["pomodoros"]
                total["focus_minutes"] += self._data[d]["focus_minutes"]
        return total

    def get_month(self) -> dict:
        """获取本月累计统计"""
        today = date.today()
        total = {"pomodoros": 0, "focus_minutes": 0}
        for day_str, day_data in self._data.items():
            try:
                d = date.fromisoformat(day_str)
                if d.year == today.year and d.month == today.month:
                    total["pomodoros"] += day_data["pomodoros"]
                    total["focus_minutes"] += day_data["focus_minutes"]
            except ValueError:
                continue
        return total

    def get_all_time(self) -> dict:
        """获取累计统计"""
        total = {"pomodoros": 0, "focus_minutes": 0}
        for day_data in self._data.values():
            total["pomodoros"] += day_data["pomodoros"]
            total["focus_minutes"] += day_data["focus_minutes"]
        return total

    def get_weekly_history(self, weeks: int = 4) -> list[dict]:
        """获取最近 N 周每周统计（用于图表展示）

        Returns:
            [{"week_start": "2024-01-15", "pomodoros": 5, "focus_minutes": 125}, ...]
        """
        today = date.today()
        result = []
        for w in range(weeks - 1, -1, -1):
            monday = today - timedelta(days=today.weekday() + w * 7)
            week_total = {"pomodoros": 0, "focus_minutes": 0}
            for i in range(7):
                d = (monday + timedelta(days=i)).isoformat()
                if d in self._data:
                    week_total["pomodoros"] += self._data[d]["pomodoros"]
                    week_total["focus_minutes"] += self._data[d]["focus_minutes"]
            result.append({
                "week_start": monday.isoformat(),
                **week_total,
            })
        return result

    def get_streak(self) -> int:
        """获取连续完成番茄的天数（连续天数）"""
        today = date.today()
        streak = 0
        check_date = today
        while True:
            day_str = check_date.isoformat()
            if day_str in self._data and self._data[day_str]["pomodoros"] > 0:
                streak += 1
                check_date -= timedelta(days=1)
            else:
                break
        return streak

    # ── 持久化 ────────────────────────────────────────────

    def load(self):
        """从 JSON 加载统计数据"""
        if not self.filepath.exists():
            self._data = {}
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._data = {}

    def save(self):
        """保存统计数据"""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def _changed(self):
        self.save()
        if self._on_change:
            self._on_change()
