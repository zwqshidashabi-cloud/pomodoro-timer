"""番茄钟桌面应用 - 程序入口"""

import sys
import os

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow


def main():
    try:
        app = MainWindow()
        app.run()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        import traceback
        from tkinter import messagebox
        messagebox.showerror("错误", f"程序发生错误:\n{e}\n\n{traceback.format_exc()}")
        sys.exit(1)


if __name__ == "__main__":
    main()
