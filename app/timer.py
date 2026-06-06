"""番茄钟计时器核心 - 状态机驱动"""

import tkinter as tk
from enum import Enum, auto
from typing import Callable


class Phase(Enum):
    """计时器时段"""
    WORK = auto()
    SHORT_BREAK = auto()
    LONG_BREAK = auto()


class State(Enum):
    """计时器状态"""
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()


# 时段中文名
PHASE_NAMES = {
    Phase.WORK: "🍅 工作时间",
    Phase.SHORT_BREAK: "☕ 短休息",
    Phase.LONG_BREAK: "🌴 长休息",
}


class PomodoroTimer:
    """番茄钟计时器，状态机实现

    状态流转:
        IDLE → RUNNING → PAUSED → RUNNING → ...
                      → IDLE (重置)
        PAUSED → IDLE (重置)
    """

    def __init__(self, get_duration: Callable[[Phase], int],
                 on_tick: Callable[[int, int, Phase, State], None] | None = None,
                 on_phase_complete: Callable[[Phase], None] | None = None,
                 get_long_break_interval: Callable[[], int] | None = None):
        """
        Args:
            get_duration: 回调函数，接收 Phase，返回该时段总秒数
            on_tick: 每秒回调 (remaining_sec, elapsed_sec, phase, state)
            on_phase_complete: 时段完成回调 (phase)
            get_long_break_interval: 可选，返回每几个番茄后长休息，默认 4
        """
        self._get_duration = get_duration
        self._on_tick = on_tick
        self._on_phase_complete = on_phase_complete
        self._get_long_break_interval_cb = get_long_break_interval

        self._phase = Phase.WORK
        self._state = State.IDLE
        self._total_sec = 0       # 当前时段总秒数
        self._remaining_sec = 0   # 剩余秒数
        self._elapsed_sec = 0     # 已消耗秒数
        self._pomodoro_count = 0  # 本流程中完成的番茄数

        # tk.after id，用于取消
        self._after_id = None
        # 持有 tk root 引用以调用 after()
        self._root = None

    # ── 属性 ──────────────────────────────────────────────

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def state(self) -> State:
        return self._state

    @property
    def remaining_sec(self) -> int:
        return self._remaining_sec

    @property
    def elapsed_sec(self) -> int:
        return self._elapsed_sec

    @property
    def total_sec(self) -> int:
        return self._total_sec

    @property
    def pomodoro_count(self) -> int:
        return self._pomodoro_count

    @property
    def progress(self) -> float:
        """返回 0.0 ~ 1.0 的进度"""
        if self._total_sec == 0:
            return 0.0
        return self._elapsed_sec / self._total_sec

    # ── 公共方法 ──────────────────────────────────────────

    def set_root(self, root):
        """设置 tkinter root 引用（必须在主线程调用）"""
        self._root = root

    def set_on_tick(self, callback):
        """设置每秒 tick 回调"""
        self._on_tick = callback

    def set_on_phase_complete(self, callback):
        """设置时段完成回调"""
        self._on_phase_complete = callback

    def start(self):
        """开始/继续计时"""
        if self._state == State.IDLE:
            self._init_phase(self._phase)
        self._state = State.RUNNING
        self._tick()

    def pause(self):
        """暂停计时"""
        if self._state == State.RUNNING:
            self._state = State.PAUSED
            self._cancel_tick()
            self._notify()

    def reset(self):
        """重置为当前时段的初始状态"""
        self._cancel_tick()
        self._state = State.IDLE
        self._init_phase(self._phase)

    def skip(self):
        """跳过当前时段，进入下一时段"""
        self._cancel_tick()
        self._on_phase_complete_core()

    def switch_phase(self, phase: Phase):
        """手动切换到指定时段"""
        self._cancel_tick()
        self._phase = phase
        self._state = State.IDLE
        self._init_phase(phase)
        self._notify()

    # ── 内部方法 ──────────────────────────────────────────

    def _init_phase(self, phase: Phase):
        """初始化时段参数"""
        self._phase = phase
        self._total_sec = self._get_duration(phase) * 60
        self._remaining_sec = self._total_sec
        self._elapsed_sec = 0

    def _tick(self):
        """每秒执行一次（安全处理根窗口已销毁的情况）"""
        if self._state != State.RUNNING:
            return

        self._remaining_sec -= 1
        self._elapsed_sec += 1
        self._notify()

        if self._remaining_sec <= 0:
            self._on_phase_complete_core()
            return

        # 继续下一 tick（安全检测根窗口是否有效）
        if self._root:
            try:
                self._after_id = self._root.after(1000, self._tick)
            except (tk.TclError, RuntimeError):
                self._state = State.IDLE
                self._after_id = None
        else:
            self._after_id = None

    def _cancel_tick(self):
        """取消待执行的 tick"""
        if self._after_id and self._root:
            try:
                self._root.after_cancel(self._after_id)
            except (tk.TclError, RuntimeError):
                pass
            self._after_id = None

    def _on_phase_complete_core(self):
        """处理时段完成"""
        self._state = State.IDLE
        completed_phase = self._phase

        if completed_phase == Phase.WORK:
            self._pomodoro_count += 1

        # 计算下一时段
        next_phase = self._next_phase(completed_phase)
        self._init_phase(next_phase)

        if self._on_phase_complete:
            try:
                self._on_phase_complete(completed_phase)
            except Exception:
                pass  # 防止回调中的 UI 错误传播到计时器核心

    def _next_phase(self, current: Phase) -> Phase:
        """根据当前时段和番茄数判定下一时段"""
        if current == Phase.WORK:
            # 工作后：判断是短休息还是长休息
            if self._pomodoro_count % self._get_long_break_interval() == 0:
                return Phase.LONG_BREAK
            return Phase.SHORT_BREAK
        else:
            # 休息后：总是回到工作
            return Phase.WORK

    def _get_long_break_interval(self) -> int:
        """获取长休息间隔"""
        if self._get_long_break_interval_cb:
            return self._get_long_break_interval_cb()
        return 4

    def _notify(self):
        """触发 on_tick 回调（安全隔离）"""
        if self._on_tick:
            try:
                self._on_tick(self._remaining_sec, self._elapsed_sec,
                              self._phase, self._state)
            except Exception:
                pass  # UI 层已有保护，防御性兜底
