"""任务列表面板"""

import tkinter as tk
from tkinter import ttk, messagebox

from app.task_manager import TaskManager


class TaskPanel(ttk.Frame):
    """任务列表面板：显示、添加、勾选、删除任务"""

    def __init__(self, master, task_manager: TaskManager, **kwargs):
        super().__init__(master, **kwargs)
        self.task_manager = task_manager

        self._checkboxes: dict[str, tk.BooleanVar] = {}
        self._build_ui()
        self.refresh()

    # ── UI 构建 ───────────────────────────────────────────

    def _build_ui(self):
        # 标题行
        header = ttk.Frame(self)
        header.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(header, text="📋 任务列表",
                  font=("Microsoft YaHei", 12, "bold")).pack(side=tk.LEFT)

        self._add_btn = ttk.Button(header, text="+ 添加", width=8,
                                    command=self._on_add)
        self._add_btn.pack(side=tk.RIGHT)

        # 任务列表容器（带滚动条）
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self._canvas = tk.Canvas(list_frame, highlightthickness=0, height=180)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical",
                                  command=self._canvas.yview)
        self._task_container = ttk.Frame(self._canvas)

        self._task_container.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        )
        self._canvas.create_window((0, 0), window=self._task_container,
                                    anchor="nw", tags="inner")
        self._canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 鼠标滚轮滚动
        self._canvas.bind("<Enter>", lambda e: self._bind_mousewheel())
        self._canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())

        # 暂无任务提示（在 refresh 中按需创建）
        self._empty_label = None

    def _bind_mousewheel(self):
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self):
        self._canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(-1 * (event.delta // 120), "units")

    # ── 任务列表渲染 ──────────────────────────────────────

    def refresh(self):
        """重新加载任务列表"""
        # 清空所有任务行
        for w in list(self._task_container.winfo_children()):
            w.destroy()
        self._checkboxes.clear()
        self._empty_label = None

        tasks = self.task_manager.get_all()

        if not tasks:
            self._empty_label = ttk.Label(self._task_container,
                                           text="暂无任务，点击「+ 添加」创建",
                                           foreground="gray",
                                           font=("Microsoft YaHei", 9))
            self._empty_label.pack(pady=20)
            return

        for task in tasks:
            self._render_task_row(task)

    def _render_task_row(self, task):
        """渲染单行任务"""
        row = ttk.Frame(self._task_container)
        row.pack(fill=tk.X, pady=1, padx=2)

        # 勾选框
        var = tk.BooleanVar(value=task.completed)
        self._checkboxes[task.id] = var
        cb = ttk.Checkbutton(row, variable=var,
                              command=lambda tid=task.id: self._on_toggle(tid))
        cb.pack(side=tk.LEFT, padx=(0, 5))

        # 任务标题
        title_text = task.title
        if task.completed:
            title_text = f"✓ {title_text}"
        label = ttk.Label(row, text=title_text,
                          font=("Microsoft YaHei", 10),
                          width=30, anchor="w")
        label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        # 番茄计数
        if task.pomodoros > 0:
            pomo_label = ttk.Label(row, text="🍅" * task.pomodoros,
                                   font=("Microsoft YaHei", 8))
            pomo_label.pack(side=tk.RIGHT, padx=(0, 5))

        # 选中当前任务按钮
        focus_btn = ttk.Button(row, text="▶", width=3,
                                command=lambda tid=task.id: self._on_focus_task(tid))
        focus_btn.pack(side=tk.RIGHT, padx=(0, 2))

        # 删除按钮
        del_btn = ttk.Button(row, text="✕", width=3,
                              command=lambda tid=task.id: self._on_delete(tid))
        del_btn.pack(side=tk.RIGHT, padx=(0, 2))

    # ── 事件处理 ──────────────────────────────────────────

    def _on_add(self):
        """弹出添加任务对话框"""
        dialog = tk.Toplevel(self.winfo_toplevel())
        dialog.title("添加任务")
        dialog.geometry("350x130")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        ttk.Label(dialog, text="任务标题：",
                  font=("Microsoft YaHei", 10)).pack(pady=(15, 5), padx=15, anchor="w")

        entry = ttk.Entry(dialog, width=40, font=("Microsoft YaHei", 10))
        entry.pack(padx=15, pady=(0, 10))
        entry.focus_set()

        result = {"title": None}

        def on_ok():
            title = entry.get().strip()
            if title:
                result["title"] = title
                dialog.destroy()
            else:
                messagebox.showwarning("提示", "请输入任务标题", parent=dialog)

        def on_cancel():
            dialog.destroy()

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=(0, 10))
        ttk.Button(btn_frame, text="确定", width=10, command=on_ok).pack(
            side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", width=10, command=on_cancel).pack(
            side=tk.LEFT, padx=5)

        entry.bind("<Return>", lambda e: on_ok())
        entry.bind("<Escape>", lambda e: on_cancel())

        dialog.wait_window()

        if result["title"]:
            self.task_manager.add(result["title"])
            self.refresh()
            self._on_task_changed()

    def _on_delete(self, task_id: str):
        if messagebox.askyesno("确认删除", "确定要删除这个任务吗？",
                                parent=self.winfo_toplevel()):
            self.task_manager.delete(task_id)
            self.refresh()
            self._on_task_changed()

    def _on_toggle(self, task_id: str):
        self.task_manager.toggle(task_id)
        self.refresh()
        self._on_task_changed()

    def _on_focus_task(self, task_id: str):
        """选中一个任务作为当前专注任务"""
        task = self.task_manager.get(task_id)
        if task:
            # 通知外部当前聚焦的任务
            if self._on_focus_callback:
                self._on_focus_callback(task)

    # ── 外部回调 ──────────────────────────────────────────

    _on_focus_callback = None
    _on_task_changed_callback = None

    def set_on_focus(self, callback):
        """设置聚焦任务时的回调"""
        self._on_focus_callback = callback

    def set_on_task_changed(self, callback):
        """设置任务变更时的回调"""
        self._on_task_changed_callback = callback

    def _on_task_changed(self):
        if self._on_task_changed_callback:
            self._on_task_changed_callback()
