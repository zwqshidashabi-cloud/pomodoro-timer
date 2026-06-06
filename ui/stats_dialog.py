"""统计弹窗"""

import tkinter as tk
from tkinter import ttk

from app.stats import Stats


class StatsDialog(tk.Toplevel):
    """显示番茄钟统计数据的弹窗"""

    def __init__(self, parent, stats: Stats, daily_goal: int = 8):
        super().__init__(parent)
        self.stats = stats
        self.daily_goal = daily_goal

        self.title("📊 统计数据")
        self.geometry("400x350")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        today = self.stats.get_today()
        week = self.stats.get_week()
        month = self.stats.get_month()
        all_time = self.stats.get_all_time()
        streak = self.stats.get_streak()

        # 今日概况（大号）
        header = ttk.Frame(self)
        header.pack(fill=tk.X, pady=(15, 5))

        ttk.Label(header, text="今日概况",
                  font=("Microsoft YaHei", 14, "bold")).pack()

        goal_text = f"今日目标: {self.daily_goal} 个番茄"
        progress = min(today["pomodoros"] / max(self.daily_goal, 1), 1.0) * 100

        ttk.Label(header, text=f"🍅 {today['pomodoros']} 个番茄  |  ⏱ {today['focus_minutes']} 分钟专注",
                  font=("Microsoft YaHei", 12)).pack(pady=(5, 2))

        # 进度条
        progress_frame = ttk.Frame(self)
        progress_frame.pack(fill=tk.X, padx=30, pady=(0, 10))
        ttk.Label(progress_frame, text=goal_text,
                  font=("Microsoft YaHei", 9)).pack(anchor="w")
        pb = ttk.Progressbar(progress_frame, length=340, mode="determinate",
                              value=progress)
        pb.pack(fill=tk.X, pady=(2, 0))
        ttk.Label(progress_frame, text=f"{progress:.0f}%",
                  font=("Microsoft YaHei", 8),
                  foreground="gray").pack(anchor="e")

        # 分隔线
        ttk.Separator(self, orient="horizontal").pack(fill=tk.X, padx=20, pady=10)

        # 详细统计
        detail = ttk.Frame(self)
        detail.pack(fill=tk.X, padx=30)

        items = [
            ("本周累计", f"🍅 {week['pomodoros']} 个  |  ⏱ {week['focus_minutes']} 分钟"),
            ("本月累计", f"🍅 {month['pomodoros']} 个  |  ⏱ {month['focus_minutes']} 分钟"),
            ("全部累计", f"🍅 {all_time['pomodoros']} 个  |  ⏱ {all_time['focus_minutes']} 分钟"),
            ("连续天数", f"🔥 连续 {streak} 天"),
        ]

        for i, (label, value) in enumerate(items):
            row = ttk.Frame(detail)
            row.pack(fill=tk.X, pady=3)
            ttk.Label(row, text=label,
                      font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
            ttk.Label(row, text=value,
                      font=("Microsoft YaHei", 10)).pack(side=tk.RIGHT)

        # 关闭按钮
        ttk.Button(self, text="关闭", width=15,
                   command=self.destroy).pack(pady=(15, 10))
