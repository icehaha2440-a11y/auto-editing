"""主窗口：侧边栏导航 + 页面切换"""
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont

from .pages.home_page import HomePage
from .pages.assets_page import AssetsPage
from .pages.transcript_page import TranscriptPage
from .pages.tts_page import TTSPage
from .pages.compose_page import ComposePage
from .pages.subtitle_page import SubtitlePage
from .pages.settings_page import SettingsPage


class NavButton(QPushButton):
    """侧边栏导航按钮"""
    def __init__(self, text, icon_text="", parent=None):
        super().__init__(parent)
        self.setText(f"  {icon_text}  {text}" if icon_text else f"  {text}")
        self.setCheckable(True)
        self.setFixedHeight(48)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding: 8px 16px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                color: #666;
                background: transparent;
                margin: 2px 8px;
            }
            QPushButton:hover {
                background: #f0f0f0;
                color: #333;
            }
            QPushButton:checked {
                background: #e8f0fe;
                color: #1a73e8;
                font-weight: bold;
            }
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("即创AI剪辑工具箱")
        self.setMinimumSize(1200, 750)
        self.resize(1400, 850)

        # 设置窗口图标
        icon_path = Path(__file__).parent.parent / "LOGO" / "favicon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # 全局样式
        self.setStyleSheet("""
            QMainWindow { background: #f8f9fa; }
            QStackedWidget { background: #f8f9fa; }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- 侧边栏 ---
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("""
            QFrame {
                background: white;
                border-right: 1px solid #e0e0e0;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo
        logo_layout = QHBoxLayout()
        logo_layout.setContentsMargins(16, 16, 16, 16)
        logo_layout.setSpacing(12)

        logo_icon = QLabel()
        logo_icon_path = Path(__file__).parent.parent / "LOGO" / "LOGO.png"
        if logo_icon_path.exists():
            from PySide6.QtGui import QPixmap
            pixmap = QPixmap(str(logo_icon_path)).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_icon.setPixmap(pixmap)
        logo_layout.addWidget(logo_icon)

        logo_text = QLabel("即创AI")
        logo_text.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        logo_text.setStyleSheet("color: #1a73e8;")
        logo_layout.addWidget(logo_text)
        logo_layout.addStretch()

        logo_widget = QWidget()
        logo_widget.setFixedHeight(64)
        logo_widget.setLayout(logo_layout)
        sidebar_layout.addWidget(logo_widget)

        # 分隔线
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #e0e0e0;")
        sidebar_layout.addWidget(sep)

        # 导航按钮
        self.nav_buttons = []
        nav_items = [
            ("首页", "\U0001f3e0"),
            ("素材库", "\U0001f4f7"),
            ("转录编辑", "\U0001f3b5"),
            ("语音合成", "\U0001f399"),
            ("自动合成", "\U0001f3ac"),
            ("字幕编辑", "\U0001f4dd"),
            ("设置", "⚙️"),
        ]

        for text, icon in nav_items:
            btn = NavButton(text, icon)
            btn.clicked.connect(lambda checked, b=btn: self._on_nav_click(b))
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        sidebar_layout.addStretch()

        # 版本信息
        ver = QLabel("  v1.0.0")
        ver.setStyleSheet("color: #999; font-size: 11px; padding: 8px;")
        sidebar_layout.addWidget(ver)

        main_layout.addWidget(sidebar)

        # --- 内容区域 ---
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("QStackedWidget { border: none; }")

        self.pages = [
            HomePage(),
            AssetsPage(),
            TranscriptPage(),
            TTSPage(),
            ComposePage(),
            SubtitlePage(),
            SettingsPage(),
        ]
        for page in self.pages:
            self.stack.addWidget(page)

        # 连接页面信号
        # 首页导航信号
        home_page = self.pages[0]  # HomePage
        home_page.navigate_to.connect(self._navigate_to_page)
        home_page.execute_workflow.connect(self._execute_workflow)
        home_page.open_task_folder.connect(self._open_task_folder)
        home_page.open_in_pr.connect(self._open_in_pr)

        # TTS 页面音频生成完成后，发送到自动合成页面
        tts_page = self.pages[3]  # TTSPage
        compose_page = self.pages[4]  # ComposePage
        tts_page.audio_generated.connect(compose_page.set_audio_path)

        main_layout.addWidget(self.stack, 1)

        # 默认选中首页
        self.nav_buttons[0].setChecked(True)

    def _on_nav_click(self, clicked_btn):
        for i, btn in enumerate(self.nav_buttons):
            if btn == clicked_btn:
                self.stack.setCurrentIndex(i)
                btn.setChecked(True)
            else:
                btn.setChecked(False)

    def _navigate_to_page(self, page_index: int):
        """导航到指定页面"""
        if 0 <= page_index < len(self.nav_buttons):
            self.nav_buttons[page_index].click()

    def _execute_workflow(self):
        """执行一键工作流"""
        home_page = self.pages[0]
        config = home_page.get_workflow_config()
        tts_page = self.pages[3]

        # 设置文案到 TTS 页面
        if config.get("text"):
            tts_page.text_input.setPlainText(config["text"])

        # 跳转到 TTS 页面
        self._navigate_to_page(3)

    def _open_task_folder(self, filename: str):
        """打开任务文件夹"""
        import subprocess
        import os
        from pathlib import Path

        # 查找文件
        output_dir = Path.home() / ".smart-edit" / "output"
        if not output_dir.exists():
            output_dir = Path.home() / "Videos"

        file_path = output_dir / filename
        if file_path.exists():
            # 打开文件所在目录并选中文件
            subprocess.Popen(f'explorer /select,"{file_path}"')
        else:
            # 直接打开目录
            subprocess.Popen(f'explorer "{output_dir}"')

    def _open_in_pr(self, filename: str):
        """在 Premiere Pro 中打开"""
        import subprocess
        import os
        from pathlib import Path

        # 查找文件
        output_dir = Path.home() / ".smart-edit" / "output"
        if not output_dir.exists():
            output_dir = Path.home() / "Videos"

        file_path = output_dir / filename
        if file_path.exists():
            # 尝试用 Premiere Pro 打开
            pr_paths = [
                r"C:\Program Files\Adobe\Adobe Premiere Pro 2024\Adobe Premiere Pro.exe",
                r"C:\Program Files\Adobe\Adobe Premiere Pro 2023\Adobe Premiere Pro.exe",
                r"C:\Program Files\Adobe\Adobe Premiere Pro 2022\Adobe Premiere Pro.exe",
            ]
            for pr_path in pr_paths:
                if os.path.exists(pr_path):
                    subprocess.Popen([pr_path, str(file_path)])
                    return
            # 如果找不到 Premiere Pro，用默认程序打开
            os.startfile(str(file_path))
