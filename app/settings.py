"""番茄钟设置模块 - 读写 JSON 持久化用户偏好"""

import json
import os
from pathlib import Path

# 数据存储目录：%APPDATA%/PomodoroTimer
DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PomodoroTimer"

# 默认设置
DEFAULT_SETTINGS = {
    "work_duration": 25,       # 工作时长（分钟）
    "short_break": 5,          # 短休息时长（分钟）
    "long_break": 15,          # 长休息时长（分钟）
    "long_break_interval": 4,  # 每几个番茄后长休息
    "sound_enabled": True,     # 声音提醒
    "notification_enabled": True,  # 桌面通知
    "auto_start_break": False,  # 工作结束后自动开始休息
    "auto_start_work": False,   # 休息结束后自动开始工作
    "daily_pomodoro_goal": 8,   # 每日目标番茄数
}


class Settings:
    """管理应用设置，使用 JSON 文件持久化"""

    def __init__(self, filepath: Path | None = None):
        self.filepath = filepath or (DATA_DIR / "settings.json")
        self._data = dict(DEFAULT_SETTINGS)
        self._ensure_data_dir()
        self.load()

    # ── 内部方法 ──────────────────────────────────────────

    def _ensure_data_dir(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    def load(self):
        """从 JSON 文件加载设置，缺失的 key 保持默认值"""
        if not self.filepath.exists():
            self.save()
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            # 只合并有效的 key，新增默认 key 自动补充
            for k in DEFAULT_SETTINGS:
                if k in loaded:
                    self._data[k] = loaded[k]
        except (json.JSONDecodeError, OSError):
            self.save()

    def save(self):
        """保存设置到 JSON 文件"""
        self._ensure_data_dir()
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    # ── 属性接口 ──────────────────────────────────────────

    def get(self, key: str):
        """获取设置值"""
        return self._data.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key: str, value):
        """设置值并立即持久化"""
        if key in DEFAULT_SETTINGS:
            self._data[key] = value
            self.save()

    def set_many(self, items: dict):
        """批量设置并保存"""
        changed = False
        for k, v in items.items():
            if k in DEFAULT_SETTINGS and self._data.get(k) != v:
                self._data[k] = v
                changed = True
        if changed:
            self.save()

    def reset_to_defaults(self):
        """恢复出厂设置"""
        self._data = dict(DEFAULT_SETTINGS)
        self.save()

    def to_dict(self):
        """返回设置的副本"""
        return dict(self._data)

    # ── 便捷属性 ──────────────────────────────────────────

    @property
    def work_duration(self) -> int:
        return self._data["work_duration"]

    @property
    def short_break(self) -> int:
        return self._data["short_break"]

    @property
    def long_break(self) -> int:
        return self._data["long_break"]

    @property
    def long_break_interval(self) -> int:
        return self._data["long_break_interval"]

    @property
    def sound_enabled(self) -> bool:
        return self._data["sound_enabled"]

    @property
    def notification_enabled(self) -> bool:
        return self._data["notification_enabled"]

    @property
    def auto_start_break(self) -> bool:
        return self._data["auto_start_break"]

    @property
    def auto_start_work(self) -> bool:
        return self._data["auto_start_work"]

    @property
    def daily_pomodoro_goal(self) -> int:
        return self._data["daily_pomodoro_goal"]
