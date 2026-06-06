"""PyInstaller 构建脚本 - 打包为单文件 .exe"""

import subprocess
import sys
from pathlib import Path


def build():
    """运行 PyInstaller 打包"""
    root_dir = Path(__file__).parent.resolve()
    icon_path = root_dir / "resources" / "icon.ico"
    if not icon_path.exists():
        icon_path = root_dir / "resources" / "icon.png"

    # 如果图标不存在，会自动使用默认图标
    icon_args = []
    if icon_path.exists():
        icon_args = ["--icon", str(icon_path)]

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",          # 单文件
        "--windowed",         # 无控制台窗口
        "--name", "PomodoroTimer",
        "--noconfirm",        # 覆盖输出目录
        *icon_args,
        # 隐式导入 — PyInstaller 可能检测不到的
        "--hidden-import", "plyer.platforms.win.notification",
        "--hidden-import", "pystray._win32",
        str(root_dir / "main.py"),
    ]

    print("🔨 开始打包...")
    print(f"命令: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=root_dir)

    if result.returncode == 0:
        dist_dir = root_dir / "dist"
        print(f"✅ 打包成功！文件位于: {dist_dir / 'PomodoroTimer.exe'}")
    else:
        print(f"❌ 打包失败，返回码: {result.returncode}")
        sys.exit(1)


def clean():
    """清理构建产物"""
    root_dir = Path(__file__).parent.resolve()
    for d in ["build", "dist", "__pycache__"]:
        path = root_dir / d
        if path.exists():
            import shutil
            shutil.rmtree(path, ignore_errors=True)
    for spec in root_dir.glob("*.spec"):
        spec.unlink()
    print("🧹 已清理构建产物")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="番茄钟打包工具")
    parser.add_argument("--clean", action="store_true", help="清理构建产物")
    args = parser.parse_args()

    if args.clean:
        clean()
    else:
        build()
