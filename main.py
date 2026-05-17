"""即创AI剪辑工具箱 启动入口"""
import sys
from pathlib import Path

# 将 smart-edit 模块加入 sys.path
# 优先使用项目目录下的 smart-edit，其次使用上级目录
SMART_EDIT_CANDIDATES = [
    Path(__file__).parent / "smart-edit",                          # Auto-editing/smart-edit
    Path(__file__).parent.parent / "smart-edit",                   # Claudecode use/smart-edit
    Path(__file__).parent.parent / ".claude" / "skills" / "smart-edit",  # 旧路径兼容
]

for candidate in SMART_EDIT_CANDIDATES:
    if candidate.exists() and (candidate / "smart_edit").is_dir():
        SKILL_DIR = str(candidate)
        if SKILL_DIR not in sys.path:
            sys.path.insert(0, SKILL_DIR)
        break

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon

from app.utils.model_manager import get_model_status
from app.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("即创AI剪辑工具箱")
    app.setOrganizationName("即创AI")

    # 设置应用图标
    icon_path = Path(__file__).parent / "LOGO" / "favicon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # 全局字体
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # 全局样式
    app.setStyleSheet("""
        * {
            font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif;
        }
        QToolTip {
            background: #333;
            color: white;
            border: none;
            padding: 6px;
            border-radius: 4px;
            font-size: 12px;
        }
    """)

    # 检查模型
    status = get_model_status()
    missing = [k for k, v in status.items() if not v]
    if missing:
        QMessageBox.warning(
            None, "模型缺失",
            f"以下模型未就绪：\n{', '.join(missing)}\n\n"
            "请运行 python copy_models.py 复制本地模型。"
        )

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
