"""番茄钟计时器 UI 组件"""

import functools
import tkinter as tk
from tkinter import ttk

from app.timer import PomodoroTimer, Phase, State, PHASE_NAMES


def safe_tk(method):
    """装饰器：捕获 tk.TclError 避免窗口销毁后报错"""
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except tk.TclError:
            pass
    return wrapper


class TimerWidget(ttk.Frame):
    """计时器显示面板：倒计时 + 进度条 + 控制按钮"""

    # 颜色主题
    COLORS = {
        Phase.WORK: "#E74C3C",       # 红色 — 工作时间
        Phase.SHORT_BREAK: "#2ECC71",  # 绿色 — 短休息
        Phase.LONG_BREAK: "#3498DB",   # 蓝色 — 长休息
    }

    def __init__(self, master, timer: PomodoroTimer, **kwargs):
        super().__init__(master, **kwargs)
        self.timer = timer

        self._build_ui()
        self._bind_timer()

    # ── UI 构建 ───────────────────────────────────────────

    def _build_ui(self):
        # 时段标签
        self._phase_label = ttk.Label(
            self, text="🍅 工作时间",
            font=("Microsoft YaHei", 14, "bold"),
            anchor="center",
        )
        self._phase_label.pack(pady=(10, 0))

        # 倒计时大数字
        self._time_label = ttk.Label(
            self, text="25:00",
            font=("Consolas", 56, "bold"),
            anchor="center",
            foreground="#E74C3C",
        )
        self._time_label.pack(pady=(5, 0))

        # 进度条
        self._progress = ttk.Progressbar(
            self, length=320, mode="determinate"
        )
        self._progress.pack(pady=(5, 5), padx=20, fill=tk.X)

        # 番茄计数
        self._count_label = ttk.Label(
            self, text="今日已完成 0 个番茄 🍅",
            font=("Microsoft YaHei", 10),
            anchor="center",
        )
        self._count_label.pack(pady=(0, 10))

        # 控制按钮区域
        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=(0, 15))

        self._start_btn = ttk.Button(
            btn_frame, text="▶ 开始", width=10,
            command=self._on_start,
        )
        self._start_btn.pack(side=tk.LEFT, padx=5)

        self._pause_btn = ttk.Button(
            btn_frame, text="⏸ 暂停", width=10,
            command=self._on_pause, state=tk.DISABLED,
        )
        self._pause_btn.pack(side=tk.LEFT, padx=5)

        self._reset_btn = ttk.Button(
            btn_frame, text="↺ 重置", width=10,
            command=self._on_reset, state=tk.DISABLED,
        )
        self._reset_btn.pack(side=tk.LEFT, padx=5)

        self._skip_btn = ttk.Button(
            btn_frame, text="⏭ 跳过", width=10,
            command=self._on_skip,
        )
        self._skip_btn.pack(side=tk.LEFT, padx=5)

        # 模式切换按钮
        mode_frame = ttk.Frame(self)
        mode_frame.pack(pady=(0, 15))

        ttk.Button(mode_frame, text="工作", width=8,
                   command=lambda: self._on_switch_phase(Phase.WORK)
                   ).pack(side=tk.LEFT, padx=3)
        ttk.Button(mode_frame, text="短休息", width=8,
                   command=lambda: self._on_switch_phase(Phase.SHORT_BREAK)
                   ).pack(side=tk.LEFT, padx=3)
        ttk.Button(mode_frame, text="长休息", width=8,
                   command=lambda: self._on_switch_phase(Phase.LONG_BREAK)
                   ).pack(side=tk.LEFT, padx=3)

        # 状态栏
        self._status_label = ttk.Label(
            self, text="准备开始",
            font=("Microsoft YaHei", 9),
            foreground="gray",
            anchor="center",
        )
        self._status_label.pack(pady=(0, 5))

    # ── 事件绑定 ──────────────────────────────────────────

    def _bind_timer(self):
        """将计时器的每秒 tick 回调连接到 UI 更新"""
        self.timer.set_on_tick(self._on_tick)
        # 注意：_on_phase_complete 由 MainWindow 设置（处理统计/通知），
        # TimerWidget 通过 on_phase_complete_ui() 响应时段完成

    @safe_tk
    def _on_tick(self, remaining_sec, elapsed_sec, phase, state):
        """每秒更新 UI（安全处理窗口已销毁的情况）"""
        mins, secs = divmod(remaining_sec, 60)
        self._time_label.config(text=f"{mins:02d}:{secs:02d}")

        progress = self.timer.progress
        self._progress["value"] = progress * 100

        color = self.COLORS.get(phase, "#E74C3C")
        self._time_label.config(foreground=color)
        self._phase_label.config(text=PHASE_NAMES.get(phase, ""))

    @safe_tk
    def on_phase_complete_ui(self, phase: Phase):
        """时段完成时的 UI 更新（由 MainWindow 在回调中调用）"""
        if phase == Phase.WORK:
            self._count_label.config(
                text=f"今日已完成 {self.timer.pomodoro_count} 个番茄 🍅"
            )
        self._update_button_states()

    # ── 按钮回调 ──────────────────────────────────────────

    def _on_start(self):
        self.timer.start()
        self._update_button_states()
        self._safe_status("⏳ 计时中...")

    def _on_pause(self):
        self.timer.pause()
        self._update_button_states()
        self._safe_status("⏸ 已暂停")

    def _on_reset(self):
        self.timer.reset()
        self._update_timer_display()
        self._update_button_states()
        self._safe_status("↺ 已重置")

    def _on_skip(self):
        self.timer.skip()
        self._update_timer_display()
        self._update_button_states()
        self._safe_status("⏭ 已跳过")

    def _on_switch_phase(self, phase: Phase):
        self.timer.switch_phase(phase)
        self._update_timer_display()
        self._update_button_states()
        self._safe_status(f"切换到 {PHASE_NAMES.get(phase, '')}")

    @safe_tk
    def _safe_status(self, text: str):
        """安全更新状态标签"""
        self._status_label.config(text=text)

    # ── 辅助方法 ──────────────────────────────────────────

    @safe_tk
    def _update_button_states(self):
        """根据当前状态设置按钮可用性"""
        state = self.timer.state
        self._start_btn.config(
            state=tk.NORMAL if state in (State.IDLE, State.PAUSED) else tk.DISABLED
        )
        self._pause_btn.config(
            state=tk.NORMAL if state == State.RUNNING else tk.DISABLED
        )
        self._reset_btn.config(
            state=tk.NORMAL if state in (State.RUNNING, State.PAUSED) else tk.DISABLED
        )

    @safe_tk
    def _update_timer_display(self):
        """刷新计时器显示"""
        remaining = self.timer.remaining_sec
        total = self.timer.total_sec
        mins, secs = divmod(remaining, 60)
        self._time_label.config(text=f"{mins:02d}:{secs:02d}")
        if total > 0:
            self._progress["value"] = (total - remaining) / total * 100
        else:
            self._progress["value"] = 0
        self._phase_label.config(
            text=PHASE_NAMES.get(self.timer.phase, "")
        )
        color = self.COLORS.get(self.timer.phase, "#E74C3C")
        self._time_label.config(foreground=color)

    @safe_tk
    def update_pomodoro_count(self, count: int):
        """更新番茄计数显示（由外部调用）"""
        self._count_label.config(text=f"今日已完成 {count} 个番茄 🍅")
