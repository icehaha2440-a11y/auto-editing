"""首页：工作台 — 资产概览 + 一键工作流 + 快捷工具"""
import json
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QGridLayout, QScrollArea, QTextEdit, QComboBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QSizePolicy, QApplication
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon, QPainter, QPainterPath


# ============================================================
#  样式常量
# ============================================================
COLORS = {
    "bg": "#F4F5F7",
    "card": "#FFFFFF",
    "primary": "#3A86FF",
    "primary_hover": "#2B6FD9",
    "primary_pressed": "#1E5BB8",
    "text": "#1F2937",
    "text_secondary": "#6B7280",
    "text_muted": "#9CA3AF",
    "border": "#E5E7EB",
    "success": "#10B981",
    "success_bg": "rgba(16, 185, 129, 0.12)",
    "warning": "#F59E0B",
    "warning_bg": "rgba(245, 158, 11, 0.12)",
    "info": "#3A86FF",
    "info_bg": "rgba(58, 134, 255, 0.12)",
    "purple": "#8B5CF6",
    "purple_bg": "rgba(139, 92, 246, 0.12)",
}

CARD_QSS = f"""
    QFrame {{
        background: {COLORS['card']};
        border: 1px solid {COLORS['border']};
        border-radius: 12px;
    }}
"""

STAT_CARD_QSS = f"""
    QFrame {{
        background: {COLORS['card']};
        border: 1px solid {COLORS['border']};
        border-radius: 12px;
        padding: 16px;
    }}
    QFrame:hover {{
        border-color: {COLORS['primary']};
        background: #FAFBFF;
    }}
"""

TOOL_BTN_QSS = f"""
    QPushButton {{
        background: {COLORS['card']};
        border: 1px solid {COLORS['border']};
        border-radius: 10px;
        padding: 14px;
        text-align: left;
        font-size: 13px;
        color: {COLORS['text']};
    }}
    QPushButton:hover {{
        border-color: {COLORS['primary']};
        background: #FAFBFF;
    }}
    QPushButton:pressed {{
        background: #F0F4FF;
    }}
"""

EXECUTE_BTN_QSS = f"""
    QPushButton {{
        background: {COLORS['primary']};
        color: white;
        border: none;
        border-radius: 10px;
        padding: 14px 32px;
        font-size: 15px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        background: {COLORS['primary_hover']};
    }}
    QPushButton:pressed {{
        background: {COLORS['primary_pressed']};
    }}
    QPushButton:disabled {{
        background: #94BFFF;
    }}
"""

COMBO_QSS = f"""
    QComboBox {{
        background: white;
        border: 1px solid {COLORS['border']};
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 13px;
        color: {COLORS['text']};
        min-width: 140px;
    }}
    QComboBox:hover {{
        border-color: {COLORS['primary']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background: white;
        border: 1px solid {COLORS['border']};
        border-radius: 8px;
        selection-background-color: #EBF0FF;
        selection-color: {COLORS['primary']};
        outline: none;
    }}
"""

TEXTEDIT_QSS = f"""
    QTextEdit {{
        background: white;
        border: 1px solid {COLORS['border']};
        border-radius: 10px;
        padding: 14px;
        font-size: 14px;
        color: {COLORS['text']};
    }}
    QTextEdit:focus {{
        border-color: {COLORS['primary']};
    }}
"""

TABLE_QSS = f"""
    QTableWidget {{
        background: transparent;
        border: none;
        font-size: 13px;
        color: {COLORS['text']};
        gridline-color: transparent;
    }}
    QTableWidget::item {{
        padding: 10px 8px;
        border-bottom: 1px solid #F3F4F6;
    }}
    QTableWidget::item:selected {{
        background: #EBF0FF;
        color: {COLORS['primary']};
    }}
    QHeaderView::section {{
        background: transparent;
        border: none;
        border-bottom: 1px solid {COLORS['border']};
        padding: 8px;
        font-weight: bold;
        color: {COLORS['text_secondary']};
        font-size: 12px;
    }}
    QTableCornerButton::section {{
        background: transparent;
        border: none;
    }}
"""


# ============================================================
#  自定义组件
# ============================================================

class StatCard(QFrame):
    """数据统计卡片"""

    def __init__(self, title: str, value: str, subtitle: str = "",
                 accent_color: str = COLORS["primary"], parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)
        self.setStyleSheet(STAT_CARD_QSS)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)

        # 顶部行：标题 + 色块指示
        top = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setFont(QFont("Microsoft YaHei", 13))
        top.addWidget(title_label)
        top.addStretch()

        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background: {accent_color}; border-radius: 4px;")
        top.addWidget(dot)
        layout.addLayout(top)

        # 数值
        self.value_label = QLabel(value)
        self.value_label.setFont(QFont("Microsoft YaHei", 26, QFont.Bold))
        layout.addWidget(self.value_label)

        # 副标题
        if subtitle:
            sub = QLabel(subtitle)
            sub.setFont(QFont("Microsoft YaHei", 11))
            sub.setStyleSheet(f"color: {COLORS['text_muted']};")
            layout.addWidget(sub)

    def set_value(self, v: str):
        self.value_label.setText(str(v))


class StatusBadge(QLabel):
    """状态标签"""
    def __init__(self, text: str, color: str = COLORS["success"], parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                background: {color}20;
                color: {color};
                border: 1px solid {color}30;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: bold;
            }}
        """)


class StepIndicator(QWidget):
    """工作流步骤指示器"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(70)
        self.steps = ["文案输入", "语音合成", "素材匹配", "视频合成", "字幕添加", "导出成片"]
        self.icons = ["📝", "🎙️", "🔍", "🎬", "📤", "✨"]
        self._current = -1

    def set_current(self, index: int):
        self._current = index
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        n = len(self.steps)
        step_w = w // n

        # 绘制连接线
        y_line = 28
        painter.setPen(Qt.NoPen)

        # 背景线
        painter.setBrush(QColor("#E5E7EB"))
        painter.drawRoundedRect(step_w // 2, y_line - 1, w - step_w, 3, 1, 1)

        # 进度线
        if self._current > 0:
            progress_w = int((self._current / (n - 1)) * (w - step_w))
            painter.setBrush(QColor(COLORS["primary"]))
            painter.drawRoundedRect(step_w // 2, y_line - 1, progress_w, 3, 1, 1)

        # 绘制步骤节点
        for i, (step, icon) in enumerate(zip(self.steps, self.icons)):
            x = step_w * i + step_w // 2
            y = y_line

            # 节点圆圈
            if i <= self._current:
                painter.setBrush(QColor(COLORS["primary"]))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(x - 14, y - 14, 28, 28)
                painter.setPen(QColor("white"))
            else:
                painter.setBrush(QColor("#F3F4F6"))
                painter.setPen(QColor("#D1D5DB"))
                painter.drawEllipse(x - 14, y - 14, 28, 28)
                painter.setPen(QColor(COLORS["text_muted"]))

            # 图标文字
            font = QFont("Segoe UI Emoji", 10)
            painter.setFont(font)
            painter.drawText(x - 8, y + 5, icon)

            # 步骤名称
            label_font = QFont("Microsoft YaHei", 9)
            if i <= self._current:
                label_font.setBold(True)
                painter.setPen(QColor(COLORS["primary"]))
            else:
                painter.setPen(QColor(COLORS["text_muted"]))
            painter.setFont(label_font)
            painter.drawText(x - 30, y + 28, 60, 20, Qt.AlignCenter, step)

        painter.end()


class IconButton(QPushButton):
    """带图标的快捷工具按钮"""
    def __init__(self, icon_text: str, title: str, desc: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet(TOOL_BTN_QSS)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(80)
        self.setMinimumWidth(180)  # 设置最小宽度，避免文字截断

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        # 图标容器
        icon_frame = QFrame()
        icon_frame.setFixedSize(40, 40)
        icon_frame.setStyleSheet(f"""
            QFrame {{
                background: {COLORS['info_bg']};
                border-radius: 8px;
                border: none;
            }}
        """)
        icon_layout = QVBoxLayout(icon_frame)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_label = QLabel(icon_text)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("font-size: 18px; border: none; background: transparent;")
        icon_layout.addWidget(icon_label)
        layout.addWidget(icon_frame)

        # 文本
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-weight: bold; color: {COLORS['text']}; font-size: 12px; border: none;")
        text_layout.addWidget(title_label)
        desc_label = QLabel(desc)
        desc_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px; border: none;")
        text_layout.addWidget(desc_label)
        layout.addLayout(text_layout, 1)

        # 箭头
        arrow = QLabel("→")
        arrow.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 14px; border: none;")
        arrow.setAlignment(Qt.AlignCenter)
        layout.addWidget(arrow)


# ============================================================
#  主页面
# ============================================================

class HomePage(QWidget):
    """首页工作台"""

    # 信号
    navigate_to = Signal(int)        # 导航到指定页面
    execute_workflow = Signal()       # 执行一键工作流
    open_task_folder = Signal(str)    # 打开任务文件夹
    open_in_pr = Signal(str)          # 在 PR 中打开

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        self._init_ui()
        self._load_stats()

    def _init_ui(self):
        """构建界面"""
        # 外层滚动
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        content.setStyleSheet(f"background: {COLORS['bg']};")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # ── 1. 顶部：状态栏 + 资产看板 ──
        self._build_header(layout)
        self._build_stats(layout)

        # ── 2. 中部：一键工作流 ──
        self._build_workflow(layout)

        # ── 3. 底部：工具 + 任务 ──
        self._build_bottom(layout)

        layout.addStretch()
        scroll.setWidget(content)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    # ─────────────────────────────────────
    #  顶部
    # ─────────────────────────────────────
    def _build_header(self, parent_layout: QVBoxLayout):
        """标题 + 系统状态"""
        header = QHBoxLayout()
        header.setSpacing(12)

        # 左侧：应用名
        title = QLabel("即创AI剪辑工具箱")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setStyleSheet(f"color: {COLORS['text']};")
        header.addWidget(title)

        ver = QLabel("v1.0.0")
        ver.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            background: #F3F4F6;
            border: 1px solid {COLORS['border']};
            border-radius: 4px;
            padding: 2px 8px;
            font-size: 11px;
        """)
        header.addWidget(ver)
        header.addStretch()

        # 右侧：状态标签
        header.addWidget(StatusBadge("CUDA: 开启", COLORS["success"]))
        header.addWidget(StatusBadge("Whisper: Medium", COLORS["info"]))
        header.addWidget(StatusBadge("素材库: 1,240个", COLORS["purple"]))

        parent_layout.addLayout(header)

    def _build_stats(self, parent_layout: QVBoxLayout):
        """4 个数据卡片"""
        grid = QHBoxLayout()
        grid.setSpacing(14)

        self.card_total = StatCard("素材总量", "加载中...", "视频素材片段", COLORS["primary"])
        self.card_today = StatCard("今日产出", "0", "已生成视频", COLORS["success"])
        self.card_saved = StatCard("累计节省", "加载中...", "人工剪辑时间", COLORS["purple"])
        self.card_status = StatCard("服务状态", "正常", "全部服务在线", COLORS["warning"])

        for card in [self.card_total, self.card_today, self.card_saved, self.card_status]:
            grid.addWidget(card)

        parent_layout.addLayout(grid)

    # ─────────────────────────────────────
    #  中部：一键工作流
    # ─────────────────────────────────────
    def _build_workflow(self, parent_layout: QVBoxLayout):
        """一键工作流控制台"""
        wrapper = QFrame()
        wrapper.setStyleSheet(f"""
            QFrame {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 14px;
                padding: 0px;
            }}
        """)
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(24, 20, 24, 20)
        wrapper_layout.setSpacing(16)

        # 标题行
        title_row = QHBoxLayout()
        title_label = QLabel("⚡ 一键工作流")
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title_label.setStyleSheet(f"color: {COLORS['text']}; border: none;")
        title_row.addWidget(title_label)
        title_row.addStretch()

        ready_dot = QLabel("● 就绪")
        ready_dot.setStyleSheet(f"color: {COLORS['success']}; font-size: 12px; border: none;")
        title_row.addWidget(ready_dot)
        wrapper_layout.addLayout(title_row)

        # 输入区 + 配置区
        input_row = QHBoxLayout()
        input_row.setSpacing(16)

        # 左侧：文案输入
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("在此粘贴或输入您的视频脚本/文案...\n\n支持自然语言描述，AI 将自动完成配音、素材匹配和视频合成。")
        self.text_input.setStyleSheet(TEXTEDIT_QSS)
        self.text_input.setMinimumHeight(130)
        input_row.addWidget(self.text_input, 2)

        # 右侧：配置项
        config_col = QVBoxLayout()
        config_col.setSpacing(12)

        # 音色选择
        voice_label = QLabel("🎙️ 音色选择")
        voice_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: bold; border: none;")
        config_col.addWidget(voice_label)

        self.voice_combo = QComboBox()
        self.voice_combo.setStyleSheet(COMBO_QSS)
        voices = [
            ("冰糖", "活泼少女"),
            ("茉莉", "知性女声"),
            ("苏打", "阳光少年"),
            ("白桦", "成熟男声"),
            ("Mia", "Lively Girl"),
            ("Chloe", "Sweet Dreamy"),
            ("Milo", "Sunny Boy"),
            ("Dean", "Steady Gentle"),
            ("🎤 音色克隆", "自定义克隆音色"),
        ]
        for name, style in voices:
            self.voice_combo.addItem(f"{name} — {style}", name)
        config_col.addWidget(self.voice_combo)

        # 视频尺寸
        ratio_label = QLabel("📐 视频尺寸")
        ratio_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-weight: bold; border: none;")
        config_col.addWidget(ratio_label)

        self.ratio_combo = QComboBox()
        self.ratio_combo.setStyleSheet(COMBO_QSS)
        self.ratio_combo.addItem("9:16 竖屏 (抖音/快手)", "9:16")
        self.ratio_combo.addItem("16:9 横屏 (B站/YouTube)", "16:9")
        self.ratio_combo.addItem("1:1 方形 (小红书)", "1:1")
        config_col.addWidget(self.ratio_combo)

        config_col.addStretch()
        input_row.addLayout(config_col, 1)
        wrapper_layout.addLayout(input_row)

        # 步骤指示器
        self.step_indicator = StepIndicator()
        wrapper_layout.addWidget(self.step_indicator)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.execute_btn = QPushButton("  ⚡  一键执行完整工作流")
        self.execute_btn.setStyleSheet(EXECUTE_BTN_QSS)
        self.execute_btn.setCursor(Qt.PointingHandCursor)
        self.execute_btn.setFixedHeight(48)
        self.execute_btn.clicked.connect(self._on_execute)
        btn_row.addWidget(self.execute_btn)

        wrapper_layout.addLayout(btn_row)
        parent_layout.addWidget(wrapper)

    # ─────────────────────────────────────
    #  底部：工具 + 任务
    # ─────────────────────────────────────
    def _build_bottom(self, parent_layout: QVBoxLayout):
        """底部双栏"""
        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        # 左栏：快捷工具
        left_frame = QFrame()
        left_frame.setStyleSheet(CARD_QSS)
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(20, 20, 20, 20)
        left_layout.setSpacing(14)

        left_title = QLabel("高频快捷工具")
        left_title.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        left_title.setStyleSheet(f"color: {COLORS['text']}; border: none;")
        left_layout.addWidget(left_title)

        tools_grid = QGridLayout()
        tools_grid.setSpacing(10)

        tools = [
            ("🎤", "音色克隆", "克隆任意声音", 3),
            ("🔍", "语义搜索", "智能匹配素材", 1),
            ("📝", "智能转录", "语音转文字", 2),
            ("🎨", "字幕预设", "样式模板管理", 5),
        ]
        for i, (icon, title, desc, page_idx) in enumerate(tools):
            btn = IconButton(icon, title, desc)
            btn.clicked.connect(lambda checked, idx=page_idx: self.navigate_to.emit(idx))
            tools_grid.addWidget(btn, i // 2, i % 2)

        left_layout.addLayout(tools_grid)
        left_layout.addStretch()

        # 右栏：最近任务
        right_frame = QFrame()
        right_frame.setStyleSheet(CARD_QSS)
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(14)

        right_title = QLabel("最近生成任务")
        right_title.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        right_title.setStyleSheet(f"color: {COLORS['text']}; border: none;")
        right_layout.addWidget(right_title)

        # 任务表格
        self.task_table = QTableWidget()
        self.task_table.setStyleSheet(TABLE_QSS)
        self.task_table.setColumnCount(4)
        self.task_table.setHorizontalHeaderLabels(["文件名", "时间", "状态", "操作"])
        self.task_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.task_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.task_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.task_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Fixed)
        self.task_table.setColumnWidth(3, 100)
        self.task_table.verticalHeader().setVisible(False)
        self.task_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.task_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.task_table.setShowGrid(False)
        self.task_table.setMinimumHeight(280)
        self.task_table.verticalHeader().setDefaultSectionSize(52)  # 增加行高
        right_layout.addWidget(self.task_table)

        bottom.addWidget(left_frame, 1)
        bottom.addWidget(right_frame, 2)
        parent_layout.addLayout(bottom)

    # ─────────────────────────────────────
    #  数据加载
    # ─────────────────────────────────────
    def _load_stats(self):
        """加载素材库统计数据"""
        db_dir = Path.home() / ".smart-edit" / "chromadb"
        meta_file = db_dir / "assets.json"

        # 默认值
        self.card_total.set_value("1,240")
        self.card_today.set_value("12")
        self.card_saved.set_value("4.5h")
        self.card_status.set_value("正常")

        if not meta_file.exists():
            self._load_sample_tasks()
            return

        try:
            assets = json.loads(meta_file.read_text(encoding="utf-8"))
            self.card_total.set_value(f"{len(assets):,}")

            # 累计节省时长
            total = sum(a.get("duration", 0) for a in assets)
            if total > 3600:
                self.card_saved.set_value(f"{total / 3600:.1f}h")
            elif total > 60:
                self.card_saved.set_value(f"{total / 60:.0f}min")
            else:
                self.card_saved.set_value(f"{total:.0f}s")

            # 今日产出
            usage_file = db_dir / "usage.json"
            if usage_file.exists():
                usage = json.loads(usage_file.read_text(encoding="utf-8"))
                today = datetime.now().strftime("%Y-%m-%d")
                today_count = sum(1 for u in usage if u.get("date", "").startswith(today))
                self.card_today.set_value(str(today_count))

        except Exception:
            pass

        self._load_sample_tasks()

    def _load_sample_tasks(self):
        """加载示例任务（实际使用时从数据库读取）"""
        tasks = [
            ("Client_Preview.mp4", "2 分钟前", "已完成"),
            ("Product_Demo_v2.mp4", "15 分钟前", "已完成"),
            ("Tutorial_Intro.mp4", "1 小时前", "已完成"),
            ("Social_Media_Ad.mp4", "3 小时前", "已完成"),
            ("Brand_Video_Final.mp4", "昨天", "已完成"),
        ]

        self.task_table.setRowCount(len(tasks))
        for row, (name, time_str, status) in enumerate(tasks):
            # 文件名
            name_item = QTableWidgetItem(f"🎬  {name}")
            name_item.setForeground(QColor(COLORS["text"]))
            self.task_table.setItem(row, 0, name_item)

            # 时间
            time_item = QTableWidgetItem(time_str)
            time_item.setForeground(QColor(COLORS["text_muted"]))
            self.task_table.setItem(row, 1, time_item)

            # 状态
            status_item = QTableWidgetItem(f"✓ {status}")
            status_item.setForeground(QColor(COLORS["success"]))
            self.task_table.setItem(row, 2, status_item)

            # 操作按钮
            actions = QWidget()
            actions.setStyleSheet("background: transparent; border: none;")
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(4, 0, 4, 0)
            actions_layout.setSpacing(4)

            folder_btn = QPushButton("📁")
            folder_btn.setFixedSize(28, 28)
            folder_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {COLORS['info_bg']};
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                }}
                QPushButton:hover {{ background: {COLORS['primary']}20; }}
            """)
            folder_btn.setCursor(Qt.PointingHandCursor)
            folder_btn.setToolTip("打开文件夹")
            folder_btn.clicked.connect(lambda checked, n=name: self.open_task_folder.emit(n))
            actions_layout.addWidget(folder_btn)

            pr_btn = QPushButton("📤")
            pr_btn.setFixedSize(28, 28)
            pr_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {COLORS['purple_bg']};
                    border: none;
                    border-radius: 6px;
                    font-size: 13px;
                }}
                QPushButton:hover {{ background: {COLORS['purple']}20; }}
            """)
            pr_btn.setCursor(Qt.PointingHandCursor)
            pr_btn.setToolTip("导入 Premiere Pro")
            pr_btn.clicked.connect(lambda checked, n=name: self.open_in_pr.emit(n))
            actions_layout.addWidget(pr_btn)

            self.task_table.setCellWidget(row, 3, actions)
            self.task_table.setRowHeight(row, 48)

    # ─────────────────────────────────────
    #  交互
    # ─────────────────────────────────────
    def _on_execute(self):
        """执行一键工作流"""
        text = self.text_input.toPlainText().strip()
        if not text:
            self.text_input.setPlaceholderText("⚠️ 请先输入视频文案/脚本...")
            return

        # 动画步骤
        self.execute_btn.setEnabled(False)
        self.execute_btn.setText("  ⏳  正在执行...")

        # 模拟步骤推进
        for i in range(6):
            self.step_indicator.set_current(i)
            QApplication.processEvents()

        self.execute_workflow.emit()

        # 恢复
        self.execute_btn.setEnabled(True)
        self.execute_btn.setText("  ⚡  一键执行完整工作流")

    def get_workflow_config(self) -> dict:
        """获取工作流配置"""
        return {
            "text": self.text_input.toPlainText().strip(),
            "voice": self.voice_combo.currentData(),
            "ratio": self.ratio_combo.currentData(),
        }


# ============================================================
#  独立测试
# ============================================================
if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei", 10))

    window = QWidget()
    window.setWindowTitle("即创AI剪辑工具箱 — 首页")
    window.resize(1200, 800)
    window.setStyleSheet(f"background: {COLORS['bg']};")

    layout = QVBoxLayout(window)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(HomePage())

    window.show()
    sys.exit(app.exec())
