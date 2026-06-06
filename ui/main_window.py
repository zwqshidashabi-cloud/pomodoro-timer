"""主窗口 - 组装所有 UI 组件 + 系统托盘 + 通知"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import winsound
import pystray
from PIL import Image, ImageDraw
# plyer lazy-imported in _notify_phase_complete for robustness

from app.timer import PomodoroTimer, Phase, State
from app.settings import Settings
from app.task_manager import TaskManager
from app.stats import Stats
from ui.timer_widget import TimerWidget
from ui.task_panel import TaskPanel
from ui.stats_dialog import StatsDialog
from ui.settings_dialog import SettingsDialog


class MainWindow:
    """主窗口控制器"""

    APP_NAME = "Pomodoro Timer"
    APP_VERSION = "1.0.0"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(self.APP_NAME)
        self.root.geometry("420x560")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # ── 初始化数据层 ──
        self.settings = Settings()
        self.task_manager = TaskManager()
        self.stats = Stats()
        self._current_focus_task_id = None

        # ── 初始化计时器（回调稍后在 _build_ui 中最终确定） ──
        self.timer = PomodoroTimer(
            get_duration=self._get_duration,
            get_long_break_interval=lambda: self.settings.long_break_interval,
        )
        self.timer.set_root(self.root)

        # ── 构建 UI ──
        self._build_ui()

        # 注册时段完成回调（TimerWidget 只设 on_tick，不影响这个）
        self.timer.set_on_phase_complete(self._on_phase_complete)

        # ── 系统托盘 ──
        self._tray_icon = None
        self._tray_thread = None

        # ── 窗口居中 ──
        self._center_window()

    # ══════════════════════════════════════════════════════
    # UI 构建
    # ══════════════════════════════════════════════════════

    def _build_ui(self):
        """构建主窗口布局"""
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # 标题栏
        title_frame = ttk.Frame(main)
        title_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(title_frame, text="🍅 番茄钟",
                  font=("Microsoft YaHei", 16, "bold")).pack(side=tk.LEFT)

        # 工具栏按钮
        ttk.Button(title_frame, text="📊", width=3,
                   command=self._open_stats).pack(side=tk.RIGHT, padx=2)
        ttk.Button(title_frame, text="⚙", width=3,
                   command=self._open_settings).pack(side=tk.RIGHT, padx=2)

        # 计时器组件
        self.timer_widget = TimerWidget(main, self.timer)
        self.timer_widget.pack(fill=tk.X, pady=(0, 10))

        # 分隔线
        ttk.Separator(main, orient="horizontal").pack(fill=tk.X, pady=5)

        # 任务列表面板
        self.task_panel = TaskPanel(main, self.task_manager)
        self.task_panel.pack(fill=tk.BOTH, expand=True)

        # 底部状态栏
        self._status_bar = ttk.Label(
            self.root, text="🍅 专注每一刻",
            font=("Microsoft YaHei", 9),
            foreground="gray", anchor="center",
            relief=tk.SUNKEN, padding=(5, 2),
        )
        self._status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        # 绑定任务聚焦回调
        self.task_panel.set_on_focus(self._on_task_focused)
        self.task_panel.set_on_task_changed(self._on_task_list_changed)

        # 更新番茄数显示
        self._refresh_pomo_count()

    def _center_window(self):
        """将窗口居中显示"""
        self.root.update_idletasks()
        w, h = 420, 560
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ══════════════════════════════════════════════════════
    # 计时器回调
    # ══════════════════════════════════════════════════════

    def _get_duration(self, phase: Phase) -> int:
        """根据时段返回时长（分钟）"""
        if phase == Phase.WORK:
            return self.settings.work_duration
        elif phase == Phase.SHORT_BREAK:
            return self.settings.short_break
        else:
            return self.settings.long_break

    def _on_timer_tick(self, remaining_sec, elapsed_sec, phase, state):
        """每秒更新（已由 TimerWidget 处理）"""
        pass

    def _on_phase_complete(self, completed_phase: Phase):
        """时段完成处理"""
        if completed_phase == Phase.WORK:
            work_minutes = self.settings.work_duration
            self.stats.record_pomodoro(work_minutes)
            self._refresh_pomo_count()

            # 为当前任务增加番茄计数
            active_tasks = self.task_manager.get_active()
            if active_tasks:
                self.task_manager.add_pomodoro(active_tasks[0].id)
                self.task_panel.refresh()

        # UI 更新
        self.timer_widget.on_phase_complete_ui(completed_phase)

        # 通知
        self._notify_phase_complete(completed_phase)

        # 自动开始
        self._auto_start_next(completed_phase)

    def _notify_phase_complete(self, phase: Phase):
        """发送时段完成通知"""
        if phase == Phase.WORK:
            title = "🎉 番茄完成！"
            message = f"太棒了！已完成 {self.timer.pomodoro_count} 个番茄，该休息一下了！"
        else:
            title = "☕ 休息结束"
            message = "休息时间到，开始新的番茄吧！"

        # 声音提醒
        if self.settings.sound_enabled:
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass

        # 桌面通知（lazy import plyer）
        if self.settings.notification_enabled:
            try:
                from plyer import notification as plyer_notif
                plyer_notif.notify(
                    title=title,
                    message=message,
                    app_name=self.APP_NAME,
                    timeout=5,
                )
            except Exception:
                pass  # notification not supported

        # 如果窗口可见，弹出提示（安全检测，避免 withdrawn / destroyed 状态）
        try:
            if self.root.winfo_exists() and self.root.state() == "normal":
                messagebox.showinfo(title, message, parent=self.root)
        except (tk.TclError, RuntimeError):
            pass

    def _auto_start_next(self, completed_phase: Phase):
        """根据设置自动开始下一时段"""
        if completed_phase == Phase.WORK:
            if self.settings.auto_start_break:
                self.timer.start()
        else:
            if self.settings.auto_start_work:
                self.timer.start()

    # ══════════════════════════════════════════════════════
    # 任务回调
    # ══════════════════════════════════════════════════════

    def _on_task_focused(self, task):
        """用户聚焦到某个任务"""
        self._current_focus_task_id = task.id
        try:
            self._status_bar.config(text=f"🎯 当前专注: {task.title}")
        except tk.TclError:
            pass

    def _on_task_list_changed(self):
        """任务列表变更"""
        self._refresh_pomo_count()

    def _refresh_pomo_count(self):
        """刷新番茄计数显示"""
        try:
            today = self.stats.get_today()
            goal = self.settings.daily_pomodoro_goal
            count = today["pomodoros"]
            self.timer_widget.update_pomodoro_count(count)

            # 更新底部状态栏（保留 "🎯" 专注提示）
            current_text = self._status_bar.cget("text")
            if current_text.startswith("🎯"):
                return  # 专注提示优先，不覆盖
            goal_text = f"🍅 {count}/{goal}  |  ⏱ {today['focus_minutes']}m"
            current_task = self.task_manager.get_current_task()
            if current_task:
                goal_text += f"  |  📋 {current_task.title}"
            self._status_bar.config(text=goal_text)
        except tk.TclError:
            pass

    # ══════════════════════════════════════════════════════
    # 弹窗
    # ══════════════════════════════════════════════════════

    def _open_stats(self):
        StatsDialog(self.root, self.stats,
                     daily_goal=self.settings.daily_pomodoro_goal)

    def _open_settings(self):
        SettingsDialog(self.root, self.settings)
        # 如果处于 IDLE 状态，刷新显示以反映新时长
        if self.timer.state == State.IDLE:
            try:
                self.timer_widget._update_timer_display()
            except tk.TclError:
                pass

    # ══════════════════════════════════════════════════════
    # 系统托盘
    # ══════════════════════════════════════════════════════

    def _create_tray_image(self) -> Image.Image:
        """生成托盘图标（32x32 红色番茄）"""
        size = 32
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # 画一个红色圆形
        draw.ellipse([4, 4, 28, 28], fill=(231, 76, 60, 255))
        # 绿色叶子
        draw.polygon([(16, 4), (12, 8), (20, 8)], fill=(46, 204, 113, 255))
        return img

    def _start_tray(self):
        """启动系统托盘（在独立线程中运行）"""
        def run_tray():
            image = self._create_tray_image()

            def on_show(icon, item):
                self.root.after(0, self._show_window)

            def on_quit(icon, item):
                self.root.after(0, self._quit_app)

            def on_toggle(icon, item):
                """切换计时器状态"""
                if self.timer.state == State.RUNNING:
                    self.root.after(0, self.timer_widget._on_pause)
                else:
                    self.root.after(0, self.timer_widget._on_start)

            # 动态菜单文本
            toggle_text = "⏸ 暂停" if self.timer.state == State.RUNNING else "▶ 开始"

            menu = pystray.Menu(
                pystray.MenuItem("🍅 Pomodoro Timer", None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(toggle_text, on_toggle),
                pystray.MenuItem("📂 显示窗口", on_show),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("退出", on_quit),
            )

            self._tray_icon = pystray.Icon(
                "pomodoro_timer", image, self.APP_NAME, menu
            )
            self._tray_icon.run()

        self._tray_thread = threading.Thread(target=run_tray, daemon=True)
        self._tray_thread.start()

    def _show_window(self):
        """显示窗口（从托盘恢复）"""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _on_close(self):
        """关闭按钮事件 → 隐藏到托盘"""
        if self._tray_icon is None:
            self._start_tray()
        self.root.withdraw()

    def _quit_app(self):
        """彻底退出"""
        if self._tray_icon:
            self._tray_icon.stop()
            self._tray_icon = None
        self.root.quit()
        self.root.destroy()

    # ══════════════════════════════════════════════════════
    # 运行
    # ══════════════════════════════════════════════════════

    def run(self):
        """启动应用"""
        self._start_tray()
        self.root.mainloop()
