"""设置弹窗"""

import tkinter as tk
from tkinter import ttk, messagebox

from app.settings import Settings, DEFAULT_SETTINGS


class SettingsDialog(tk.Toplevel):
    """设置弹窗，允许用户自定义番茄钟参数"""

    def __init__(self, parent, settings: Settings):
        super().__init__(parent)
        self.settings = settings
        self._changes = {}

        self.title("⚙ 设置")
        self.geometry("380x420")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        # ── 时长设置 ────────────────────────────────────
        group1 = ttk.LabelFrame(self, text="⏱ 时段时长（分钟）", padding=10)
        group1.pack(fill=tk.X, padx=15, pady=(15, 5))

        self._work_var = tk.IntVar(value=self.settings.work_duration)
        self._short_var = tk.IntVar(value=self.settings.short_break)
        self._long_var = tk.IntVar(value=self.settings.long_break)
        self._interval_var = tk.IntVar(value=self.settings.long_break_interval)

        def make_spin(frame, label, var, from_, to):
            row = ttk.Frame(frame)
            row.pack(fill=tk.X, pady=3)
            ttk.Label(row, text=label, width=18,
                      font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
            spin = ttk.Spinbox(row, from_=from_, to=to, textvariable=var,
                                width=5, font=("Microsoft YaHei", 10))
            spin.pack(side=tk.RIGHT)
            ttk.Label(row, text="分钟", font=("Microsoft YaHei", 10)).pack(
                side=tk.RIGHT, padx=(0, 5))

        make_spin(group1, "🍅 工作时长", self._work_var, 1, 120)
        make_spin(group1, "☕ 短休息时长", self._short_var, 1, 30)
        make_spin(group1, "🌴 长休息时长", self._long_var, 1, 60)
        make_spin(group1, "长休息间隔（番茄数）", self._interval_var, 1, 10)

        # ── 行为设置 ────────────────────────────────────
        group2 = ttk.LabelFrame(self, text="🔔 行为和通知", padding=10)
        group2.pack(fill=tk.X, padx=15, pady=5)

        self._sound_var = tk.BooleanVar(value=self.settings.sound_enabled)
        self._notif_var = tk.BooleanVar(value=self.settings.notification_enabled)
        self._auto_break_var = tk.BooleanVar(value=self.settings.auto_start_break)
        self._auto_work_var = tk.BooleanVar(value=self.settings.auto_start_work)

        ttk.Checkbutton(group2, text="启用声音提醒",
                        variable=self._sound_var).pack(anchor="w", pady=2)
        ttk.Checkbutton(group2, text="启用桌面通知",
                        variable=self._notif_var).pack(anchor="w", pady=2)
        ttk.Checkbutton(group2, text="工作结束后自动开始休息",
                        variable=self._auto_break_var).pack(anchor="w", pady=2)
        ttk.Checkbutton(group2, text="休息结束后自动开始工作",
                        variable=self._auto_work_var).pack(anchor="w", pady=2)

        # ── 按钮 ────────────────────────────────────────
        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=(10, 15))

        ttk.Button(btn_frame, text="✅ 保存", width=12,
                   command=self._on_save).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="↺ 恢复默认", width=12,
                   command=self._on_reset).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", width=12,
                   command=self.destroy).pack(side=tk.LEFT, padx=5)

    def _on_save(self):
        """保存设置"""
        changes = {
            "work_duration": self._work_var.get(),
            "short_break": self._short_var.get(),
            "long_break": self._long_var.get(),
            "long_break_interval": self._interval_var.get(),
            "sound_enabled": self._sound_var.get(),
            "notification_enabled": self._notif_var.get(),
            "auto_start_break": self._auto_break_var.get(),
            "auto_start_work": self._auto_work_var.get(),
        }
        self.settings.set_many(changes)
        messagebox.showinfo("提示", "设置已保存！部分设置将在下次时段切换时生效。",
                            parent=self)
        self.destroy()

    def _on_reset(self):
        """恢复默认设置"""
        if messagebox.askyesno("确认", "确定要恢复默认设置吗？", parent=self):
            self.settings.reset_to_defaults()
            # 更新 UI 变量
            self._work_var.set(DEFAULT_SETTINGS["work_duration"])
            self._short_var.set(DEFAULT_SETTINGS["short_break"])
            self._long_var.set(DEFAULT_SETTINGS["long_break"])
            self._interval_var.set(DEFAULT_SETTINGS["long_break_interval"])
            self._sound_var.set(DEFAULT_SETTINGS["sound_enabled"])
            self._notif_var.set(DEFAULT_SETTINGS["notification_enabled"])
            self._auto_break_var.set(DEFAULT_SETTINGS["auto_start_break"])
            self._auto_work_var.set(DEFAULT_SETTINGS["auto_start_work"])
