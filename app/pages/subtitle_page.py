"""字幕编辑模块 — 一键智能字幕工作流 (Smart Subtitle Workflow)"""
import json
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QStackedWidget, QSlider, QComboBox, QSpinBox, QCheckBox,
    QLineEdit, QTextEdit, QFileDialog, QColorDialog, QProgressBar,
    QApplication, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor, QPixmap, QPainter, QPen, QBrush, QDragEnterEvent, QDropEvent

from ..utils.subtitle_renderer import SubtitleRenderer, SubtitleStyle


# ============================================================
#  设计常量
# ============================================================
class DesignTokens:
    """设计规范常量"""
    # 颜色
    BG_PRIMARY = "#0A0A0F"
    BG_SECONDARY = "#12121A"
    BG_CARD = "#1A1A25"
    BG_CARD_HOVER = "#22222F"
    BG_INPUT = "#15151F"

    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#8E8EA0"
    TEXT_MUTED = "#5A5A6E"

    ACCENT = "#6C5CE7"
    ACCENT_HOVER = "#7D6FF0"
    ACCENT_SUBTLE = "rgba(108, 92, 231, 0.15)"

    SUCCESS = "#00D2A0"
    SUCCESS_SUBTLE = "rgba(0, 210, 160, 0.15)"

    WARNING = "#FFB800"
    ERROR = "#FF4757"

    BORDER = "#2A2A3A"
    BORDER_LIGHT = "#333345"

    # 圆角
    RADIUS_SM = 8
    RADIUS_MD = 12
    RADIUS_LG = 16
    RADIUS_XL = 20

    # 间距
    SPACE_XS = 4
    SPACE_SM = 8
    SPACE_MD = 16
    SPACE_LG = 24
    SPACE_XL = 32
    SPACE_2XL = 48
    SPACE_3XL = 64


# ============================================================
#  样式表
# ============================================================
STYLES = {
    "page": f"""
        QWidget {{
            background: {DesignTokens.BG_PRIMARY};
            color: {DesignTokens.TEXT_PRIMARY};
            font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif;
        }}
    """,

    "card": f"""
        QFrame {{
            background: {DesignTokens.BG_CARD};
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_LG}px;
        }}
    """,

    "card_hover": f"""
        QFrame {{
            background: {DesignTokens.BG_CARD_HOVER};
            border: 1px solid {DesignTokens.ACCENT};
            border-radius: {DesignTokens.RADIUS_LG}px;
        }}
    """,

    "primary_btn": f"""
        QPushButton {{
            background: {DesignTokens.ACCENT};
            color: white;
            border: none;
            border-radius: {DesignTokens.RADIUS_MD}px;
            padding: 14px 32px;
            font-size: 15px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background: {DesignTokens.ACCENT_HOVER};
        }}
        QPushButton:disabled {{
            background: {DesignTokens.BG_CARD};
            color: {DesignTokens.TEXT_MUTED};
        }}
    """,

    "secondary_btn": f"""
        QPushButton {{
            background: {DesignTokens.BG_CARD};
            color: {DesignTokens.TEXT_PRIMARY};
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_MD}px;
            padding: 10px 20px;
            font-size: 13px;
        }}
        QPushButton:hover {{
            background: {DesignTokens.BG_CARD_HOVER};
            border-color: {DesignTokens.ACCENT};
        }}
    """,

    "ghost_btn": f"""
        QPushButton {{
            background: transparent;
            color: {DesignTokens.TEXT_SECONDARY};
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_SM}px;
            padding: 8px 16px;
            font-size: 12px;
        }}
        QPushButton:hover {{
            color: {DesignTokens.TEXT_PRIMARY};
            border-color: {DesignTokens.TEXT_SECONDARY};
        }}
    """,

    "input": f"""
        QLineEdit, QTextEdit {{
            background: {DesignTokens.BG_INPUT};
            color: {DesignTokens.TEXT_PRIMARY};
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_SM}px;
            padding: 10px 14px;
            font-size: 13px;
        }}
        QLineEdit:focus, QTextEdit:focus {{
            border-color: {DesignTokens.ACCENT};
        }}
    """,

    "combo": f"""
        QComboBox {{
            background: {DesignTokens.BG_INPUT};
            color: #FFFFFF;
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_SM}px;
            padding: 6px 12px;
            font-size: 13px;
            min-width: 120px;
            min-height: 30px;
        }}
        QComboBox:hover {{
            border-color: {DesignTokens.ACCENT};
        }}
        QComboBox::drop-down {{
            border: none;
            width: 24px;
        }}
        QComboBox QAbstractItemView {{
            background: {DesignTokens.BG_CARD};
            color: #FFFFFF;
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_SM}px;
            selection-background-color: {DesignTokens.ACCENT};
            selection-color: #FFFFFF;
            padding: 4px;
        }}
        QComboBox QAbstractItemView::item {{
            min-height: 28px;
            padding: 4px 8px;
        }}
    """,

    "spin": f"""
        QSpinBox {{
            background: {DesignTokens.BG_INPUT};
            color: #FFFFFF;
            border: 1px solid {DesignTokens.BORDER};
            border-radius: {DesignTokens.RADIUS_SM}px;
            padding: 6px 12px;
            font-size: 13px;
            min-height: 30px;
        }}
        QSpinBox:hover {{
            border-color: {DesignTokens.ACCENT};
        }}
        QSpinBox::up-button, QSpinBox::down-button {{
            background: {DesignTokens.BG_CARD};
            border: none;
            width: 20px;
        }}
    """,

    "slider": f"""
        QSlider::groove:horizontal {{
            background: {DesignTokens.BG_CARD};
            height: 4px;
            border-radius: 2px;
        }}
        QSlider::handle:horizontal {{
            background: {DesignTokens.ACCENT};
            width: 16px;
            height: 16px;
            margin: -6px 0;
            border-radius: 8px;
        }}
        QSlider::sub-page:horizontal {{
            background: {DesignTokens.ACCENT};
            border-radius: 2px;
        }}
    """,

    "checkbox": f"""
        QCheckBox {{
            color: {DesignTokens.TEXT_PRIMARY};
            font-size: 13px;
            spacing: 8px;
        }}
        QCheckBox::indicator {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
            border: 2px solid {DesignTokens.BORDER};
            background: {DesignTokens.BG_INPUT};
        }}
        QCheckBox::indicator:checked {{
            background: {DesignTokens.ACCENT};
            border-color: {DesignTokens.ACCENT};
        }}
    """,

    "progress": f"""
        QProgressBar {{
            background: {DesignTokens.BG_CARD};
            border: none;
            border-radius: 4px;
            height: 8px;
            text-align: center;
        }}
        QProgressBar::chunk {{
            background: {DesignTokens.ACCENT};
            border-radius: 4px;
        }}
    """,

    "step_active": f"""
        QLabel {{
            color: {DesignTokens.ACCENT};
            font-size: 13px;
            font-weight: bold;
        }}
    """,

    "step_done": f"""
        QLabel {{
            color: {DesignTokens.SUCCESS};
            font-size: 13px;
        }}
    """,

    "step_pending": f"""
        QLabel {{
            color: {DesignTokens.TEXT_MUTED};
            font-size: 13px;
        }}
    """,
}


# ============================================================
#  自定义组件
# ============================================================

class DropZone(QFrame):
    """拖拽上传区域"""
    file_dropped = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFixedHeight(200)
        self._is_hover = False
        self._update_style()

    def _update_style(self):
        border_color = DesignTokens.ACCENT if self._is_hover else DesignTokens.BORDER
        self.setStyleSheet(f"""
            QFrame {{
                background: {DesignTokens.BG_CARD};
                border: 2px dashed {border_color};
                border-radius: {DesignTokens.RADIUS_XL}px;
            }}
        """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            self._is_hover = True
            self._update_style()
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._is_hover = False
        self._update_style()

    def dropEvent(self, event: QDropEvent):
        self._is_hover = False
        self._update_style()
        urls = event.mimeData().urls()
        if urls:
            self.file_dropped.emit(urls[0].toLocalFile())

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()

        # 图标
        painter.setPen(QColor(DesignTokens.TEXT_MUTED))
        painter.setFont(QFont("Segoe UI", 36))
        painter.drawText(0, 0, w, h - 60, Qt.AlignCenter, "🎬")

        # 文字
        painter.setPen(QColor(DesignTokens.TEXT_SECONDARY))
        painter.setFont(QFont("Microsoft YaHei", 14))
        painter.drawText(0, 50, w, h - 60, Qt.AlignCenter, "拖拽视频文件到此处")

        # 提示
        painter.setPen(QColor(DesignTokens.TEXT_MUTED))
        painter.setFont(QFont("Microsoft YaHei", 11))
        painter.drawText(0, 80, w, h - 60, Qt.AlignCenter, "支持 MP4 / MOV / AVI / MKV")

        painter.end()


class StepIndicator(QWidget):
    """步骤指示器"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(60)
        self.steps = [
            ("提取音频", "🎵"),
            ("语音转文字", "📝"),
            ("AI 语义重构", "🤖"),
            ("生成字幕轴", "⏱️"),
        ]
        self._current = -1

    def set_current(self, index: int):
        self._current = index
        self.update()

    def set_done(self, index: int):
        """标记某步骤完成"""
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        n = len(self.steps)
        step_w = w // n
        y = 30

        # 背景线
        painter.setPen(QPen(QColor(DesignTokens.BORDER), 2))
        painter.drawLine(step_w // 2, y, w - step_w // 2, y)

        # 进度线
        if self._current > 0:
            progress_w = int((self._current / (n - 1)) * (w - step_w))
            painter.setPen(QPen(QColor(DesignTokens.ACCENT), 2))
            painter.drawLine(step_w // 2, y, step_w // 2 + progress_w, y)

        for i, (label, icon) in enumerate(self.steps):
            x = step_w * i + step_w // 2

            # 节点
            if i < self._current:
                # 已完成
                painter.setBrush(QColor(DesignTokens.SUCCESS))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(x - 12, y - 12, 24, 24)
                painter.setPen(QColor("white"))
                painter.setFont(QFont("Segoe UI", 10))
                painter.drawText(x - 6, y + 5, "✓")
            elif i == self._current:
                # 当前
                painter.setBrush(QColor(DesignTokens.ACCENT))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(x - 12, y - 12, 24, 24)
                painter.setPen(QColor("white"))
                painter.setFont(QFont("Segoe UI", 12))
                painter.drawText(x - 7, y + 5, icon)
            else:
                # 待处理
                painter.setBrush(QColor(DesignTokens.BG_CARD))
                painter.setPen(QPen(QColor(DesignTokens.BORDER), 2))
                painter.drawEllipse(x - 12, y - 12, 24, 24)

            # 标签
            if i <= self._current:
                painter.setPen(QColor(DesignTokens.TEXT_PRIMARY))
            else:
                painter.setPen(QColor(DesignTokens.TEXT_MUTED))
            painter.setFont(QFont("Microsoft YaHei", 10))
            painter.drawText(x - 40, y + 20, 80, 20, Qt.AlignCenter, label)

        painter.end()


class PreviewCanvas(QFrame):
    """字幕预览画布"""
    position_changed = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: #000000; border-radius: {DesignTokens.RADIUS_MD}px;")
        self.setCursor(Qt.CrossCursor)

        self._subtitle_text = ""
        self._style = SubtitleStyle()
        self._pos_x = 50
        self._pos_y = 90
        self._dragging = False

    def set_subtitle(self, text, style):
        self._subtitle_text = text
        self._style = style
        self.update()

    def set_position(self, x, y):
        self._pos_x = max(0, min(100, x))
        self._pos_y = max(0, min(100, y))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        w, h = self.width(), self.height()

        # 纯黑背景
        painter.fillRect(0, 0, w, h, QColor("#000000"))

        # 安全区域
        painter.setPen(QPen(QColor("#1A1A1A"), 1))
        painter.drawRect(8, 8, w - 16, h - 16)

        if not self._subtitle_text:
            painter.setPen(QColor(DesignTokens.TEXT_MUTED))
            painter.setFont(QFont("Microsoft YaHei", 12))
            painter.drawText(0, 0, w, h, Qt.AlignCenter, "等待字幕生成...")
            painter.end()
            return

        # 计算位置
        x = int(w * self._pos_x / 100)
        y = int(h * self._pos_y / 100)

        # 字体大小自适应
        font_size = max(10, min(self._style.font_size, w // 12, h // 8))
        font = QFont(self._style.font_family, font_size)
        font.setBold(self._style.bold)
        font.setItalic(self._style.italic)
        painter.setFont(font)

        metrics = painter.fontMetrics()
        text_rect = metrics.boundingRect(0, 0, w - 20, h - 20, Qt.AlignCenter | Qt.TextWordWrap, self._subtitle_text)

        # 绘制阴影
        if self._style.shadow_offset > 0:
            painter.setPen(QColor(self._style.shadow_color))
            shadow_rect = text_rect.translated(
                x - text_rect.width() // 2 + self._style.shadow_offset,
                y - text_rect.height() // 2 + self._style.shadow_offset
            )
            painter.drawText(shadow_rect, Qt.AlignCenter | Qt.TextWordWrap, self._subtitle_text)

        # 绘制描边
        if self._style.outline_width > 0:
            painter.setPen(QPen(QColor(self._style.outline_color), self._style.outline_width * 2))
            draw_rect = text_rect.translated(x - text_rect.width() // 2, y - text_rect.height() // 2)
            painter.drawText(draw_rect, Qt.AlignCenter | Qt.TextWordWrap, self._subtitle_text)

        # 绘制文字
        painter.setPen(QColor(self._style.color))
        draw_rect = text_rect.translated(x - text_rect.width() // 2, y - text_rect.height() // 2)
        painter.drawText(draw_rect, Qt.AlignCenter | Qt.TextWordWrap, self._subtitle_text)

        # 位置标记
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(DesignTokens.ACCENT))
        painter.drawEllipse(x - 3, y - 3, 6, 6)

        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._update_pos(event.position().x(), event.position().y())

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._update_pos(event.position().x(), event.position().y())

    def mouseReleaseEvent(self, event):
        self._dragging = False

    def _update_pos(self, x, y):
        w, h = self.width(), self.height()
        self._pos_x = max(0, min(100, int(x * 100 / w)))
        self._pos_y = max(0, min(100, int(y * 100 / h)))
        self.position_changed.emit(self._pos_x, self._pos_y)
        self.update()


# ============================================================
#  主页面
# ============================================================

class SubtitlePage(QWidget):
    """一键智能字幕工作流"""

    # 信号：与后端对接
    request_transcribe = Signal(str)       # 请求转录 (video_path)
    request_ai_optimize = Signal(str, str, bool)  # 请求AI优化 (whisper_text, context, enable_ai)
    request_export = Signal(str, object)   # 请求导出 (output_path, style)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(STYLES["page"])

        self._video_path = None
        self._srt_path = None
        self._subtitles = []
        self._current_style = SubtitleStyle()

        self._renderer = SubtitleRenderer()
        self._init_ui()

    def _init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 状态机
        self._stack = QStackedWidget()

        # 三个状态页面
        self._setup_page = self._create_setup_page()
        self._processing_page = self._create_processing_page()
        self._review_page = self._create_review_page()

        self._stack.addWidget(self._setup_page)
        self._stack.addWidget(self._processing_page)
        self._stack.addWidget(self._review_page)

        layout.addWidget(self._stack)

        # 默认显示导入页面
        self._stack.setCurrentIndex(0)

    # ─────────────────────────────────────────
    #  状态一：导入与预配置
    # ─────────────────────────────────────────
    def _create_setup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(DesignTokens.SPACE_3XL, DesignTokens.SPACE_2XL,
                                  DesignTokens.SPACE_3XL, DesignTokens.SPACE_3XL)
        layout.setSpacing(DesignTokens.SPACE_XL)

        # 标题
        title = QLabel("智能字幕生成")
        title.setFont(QFont("Microsoft YaHei", 28, QFont.Bold))
        title.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY};")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("导入视频，AI 自动识别语音并生成精准字幕")
        subtitle.setStyleSheet(f"color: {DesignTokens.TEXT_SECONDARY}; font-size: 14px;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        layout.addSpacing(DesignTokens.SPACE_LG)

        # 拖拽上传区域
        self._drop_zone = DropZone()
        self._drop_zone.file_dropped.connect(self._on_file_dropped)
        layout.addWidget(self._drop_zone)

        # 或者点击选择
        select_btn = QPushButton("或点击选择文件")
        select_btn.setStyleSheet(STYLES["ghost_btn"])
        select_btn.setCursor(Qt.PointingHandCursor)
        select_btn.clicked.connect(self._browse_file)
        layout.addWidget(select_btn, alignment=Qt.AlignCenter)

        # 配置区域（初始隐藏）
        self._config_frame = QFrame()
        self._config_frame.setStyleSheet(STYLES["card"])
        self._config_frame.setVisible(False)
        config_layout = QVBoxLayout(self._config_frame)
        config_layout.setContentsMargins(DesignTokens.SPACE_LG, DesignTokens.SPACE_LG,
                                         DesignTokens.SPACE_LG, DesignTokens.SPACE_LG)
        config_layout.setSpacing(DesignTokens.SPACE_MD)

        # 视频路径显示
        self._video_path_label = QLabel("未选择文件")
        self._video_path_label.setStyleSheet(f"color: {DesignTokens.TEXT_SECONDARY}; font-size: 12px;")
        config_layout.addWidget(self._video_path_label)

        # 专属词汇/背景
        context_label = QLabel("视频专属词汇 / 背景信息（可选）")
        context_label.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY}; font-size: 13px; font-weight: bold;")
        config_layout.addWidget(context_label)

        self._context_input = QTextEdit()
        self._context_input.setStyleSheet(STYLES["input"])
        self._context_input.setPlaceholderText("输入视频中可能出现的专业词汇、人名、品牌名等，帮助 AI 更准确地识别...")
        self._context_input.setMaximumHeight(80)
        config_layout.addWidget(self._context_input)

        # AI 深度纠错开关
        ai_layout = QHBoxLayout()
        self._ai_toggle = QCheckBox("开启 AI 深度纠错与智能断句")
        self._ai_toggle.setStyleSheet(STYLES["checkbox"])
        self._ai_toggle.setChecked(True)
        ai_layout.addWidget(self._ai_toggle)

        ai_desc = QLabel("使用大模型优化转录结果，修正错别字并智能分段")
        ai_desc.setStyleSheet(f"color: {DesignTokens.TEXT_MUTED}; font-size: 11px;")
        ai_layout.addWidget(ai_desc)
        ai_layout.addStretch()

        config_layout.addLayout(ai_layout)

        layout.addWidget(self._config_frame)

        layout.addStretch()

        # 开始按钮
        self._start_btn = QPushButton("  🚀  开始智能生成")
        self._start_btn.setStyleSheet(STYLES["primary_btn"])
        self._start_btn.setCursor(Qt.PointingHandCursor)
        self._start_btn.setEnabled(False)
        self._start_btn.setFixedHeight(52)
        self._start_btn.clicked.connect(self._on_start)
        layout.addWidget(self._start_btn, alignment=Qt.AlignCenter)

        return page

    # ─────────────────────────────────────────
    #  状态二：沉浸式处理中
    # ─────────────────────────────────────────
    def _create_processing_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(DesignTokens.SPACE_3XL, DesignTokens.SPACE_3XL,
                                  DesignTokens.SPACE_3XL, DesignTokens.SPACE_3XL)
        layout.setSpacing(DesignTokens.SPACE_XL)

        layout.addStretch()

        # 处理标题
        self._process_title = QLabel("正在处理视频...")
        self._process_title.setFont(QFont("Microsoft YaHei", 22, QFont.Bold))
        self._process_title.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY};")
        self._process_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._process_title)

        # 步骤指示器
        self._step_indicator = StepIndicator()
        layout.addWidget(self._step_indicator)

        # 当前步骤描述
        self._step_desc = QLabel("准备中...")
        self._step_desc.setStyleSheet(f"color: {DesignTokens.TEXT_SECONDARY}; font-size: 14px;")
        self._step_desc.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._step_desc)

        # 进度条
        self._progress_bar = QProgressBar()
        self._progress_bar.setStyleSheet(STYLES["progress"])
        self._progress_bar.setFixedHeight(8)
        self._progress_bar.setRange(0, 0)  # 不确定进度
        layout.addWidget(self._progress_bar)

        layout.addSpacing(DesignTokens.SPACE_LG)

        # 取消按钮
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet(STYLES["ghost_btn"])
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self._on_cancel)
        layout.addWidget(cancel_btn, alignment=Qt.AlignCenter)

        layout.addStretch()

        return page

    # ─────────────────────────────────────────
    #  状态三：预览与 ASS 样式微调
    # ─────────────────────────────────────────
    def _create_review_page(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(DesignTokens.SPACE_LG, DesignTokens.SPACE_LG,
                                  DesignTokens.SPACE_LG, DesignTokens.SPACE_LG)
        layout.setSpacing(DesignTokens.SPACE_LG)

        # 左侧：预览区域
        preview_container = QFrame()
        preview_container.setStyleSheet(STYLES["card"])
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(DesignTokens.SPACE_LG, DesignTokens.SPACE_LG,
                                          DesignTokens.SPACE_LG, DesignTokens.SPACE_LG)
        preview_layout.setSpacing(DesignTokens.SPACE_MD)

        # 预览控制栏
        preview_ctrl = QHBoxLayout()

        self._preview_mode = QComboBox()
        self._preview_mode.setStyleSheet(STYLES["combo"])
        self._preview_mode.addItems(["竖版 9:16", "横版 16:9"])
        self._preview_mode.currentTextChanged.connect(self._on_preview_mode_changed)
        preview_ctrl.addWidget(self._preview_mode)

        preview_ctrl.addStretch()

        self._pos_label = QLabel("位置: (50%, 90%)")
        self._pos_label.setStyleSheet(f"color: {DesignTokens.TEXT_MUTED}; font-size: 12px;")
        preview_ctrl.addWidget(self._pos_label)

        preview_layout.addLayout(preview_ctrl)

        # 预览画布
        canvas_container = QFrame()
        canvas_container.setStyleSheet(f"background: #111111; border-radius: {DesignTokens.RADIUS_MD}px; padding: 12px;")
        canvas_layout = QVBoxLayout(canvas_container)
        canvas_layout.setContentsMargins(12, 12, 12, 12)

        self._preview_canvas = PreviewCanvas()
        self._preview_canvas.setFixedSize(270, 480)  # 默认竖版
        self._preview_canvas.position_changed.connect(self._on_position_changed)
        canvas_layout.addWidget(self._preview_canvas, alignment=Qt.AlignCenter)

        self._size_label = QLabel("9:16 (270×480)")
        self._size_label.setStyleSheet(f"color: {DesignTokens.TEXT_MUTED}; font-size: 11px;")
        self._size_label.setAlignment(Qt.AlignCenter)
        canvas_layout.addWidget(self._size_label)

        preview_layout.addWidget(canvas_container, alignment=Qt.AlignCenter)

        layout.addWidget(preview_container, 2)

        # 右侧：样式控制面板
        style_panel = QFrame()
        style_panel.setStyleSheet(STYLES["card"])
        style_panel.setMaximumWidth(320)
        style_layout = QVBoxLayout(style_panel)
        style_layout.setContentsMargins(DesignTokens.SPACE_LG, DesignTokens.SPACE_LG,
                                        DesignTokens.SPACE_LG, DesignTokens.SPACE_LG)
        style_layout.setSpacing(DesignTokens.SPACE_MD)

        # 面板标题
        panel_title = QLabel("字幕样式")
        panel_title.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        panel_title.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY};")
        style_layout.addWidget(panel_title)

        # 位置控制
        pos_section = self._create_section("位置")
        pos_layout = QVBoxLayout()
        pos_layout.setSpacing(DesignTokens.SPACE_SM)

        # Y 轴滑块
        y_row = QHBoxLayout()
        y_row.addWidget(QLabel("Y:"))
        self._y_slider = QSlider(Qt.Horizontal)
        self._y_slider.setStyleSheet(STYLES["slider"])
        self._y_slider.setRange(0, 100)
        self._y_slider.setValue(90)
        self._y_slider.valueChanged.connect(self._on_y_changed)
        y_row.addWidget(self._y_slider)
        self._y_value = QLabel("90%")
        self._y_value.setStyleSheet(f"color: {DesignTokens.TEXT_SECONDARY}; font-size: 12px; min-width: 35px;")
        y_row.addWidget(self._y_value)
        pos_layout.addLayout(y_row)

        # X 轴滑块
        x_row = QHBoxLayout()
        x_row.addWidget(QLabel("X:"))
        self._x_slider = QSlider(Qt.Horizontal)
        self._x_slider.setStyleSheet(STYLES["slider"])
        self._x_slider.setRange(0, 100)
        self._x_slider.setValue(50)
        self._x_slider.valueChanged.connect(self._on_x_changed)
        x_row.addWidget(self._x_slider)
        self._x_value = QLabel("50%")
        self._x_value.setStyleSheet(f"color: #E0E0E0; font-size: 12px; min-width: 35px;")
        x_row.addWidget(self._x_value)
        pos_layout.addLayout(x_row)

        # 重置按钮
        reset_btn = QPushButton("重置位置")
        reset_btn.setStyleSheet(STYLES["ghost_btn"])
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_position)
        pos_layout.addWidget(reset_btn)

        pos_section.layout().addLayout(pos_layout)
        style_layout.addWidget(pos_section)

        # 字体设置
        font_section = self._create_section("字体")
        font_layout = QVBoxLayout()
        font_layout.setSpacing(DesignTokens.SPACE_SM)

        # 字体选择
        font_row = QHBoxLayout()
        font_label = QLabel("字体:")
        font_label.setStyleSheet("color: #E0E0E0;")
        font_row.addWidget(font_label)
        self._font_combo = QComboBox()
        self._font_combo.setStyleSheet(STYLES["combo"])
        self._font_combo.addItems(["Microsoft YaHei", "SimHei", "SimSun", "KaiTi", "Arial", "Helvetica"])
        self._font_combo.currentTextChanged.connect(self._on_style_changed)
        font_row.addWidget(self._font_combo)
        font_layout.addLayout(font_row)

        # 字号
        size_row = QHBoxLayout()
        size_label = QLabel("大小:")
        size_label.setStyleSheet("color: #E0E0E0;")
        size_row.addWidget(size_label)
        self._font_size = QSpinBox()
        self._font_size.setStyleSheet(STYLES["spin"])
        self._font_size.setRange(12, 72)
        self._font_size.setValue(24)
        self._font_size.valueChanged.connect(self._on_style_changed)
        size_row.addWidget(self._font_size)
        font_layout.addLayout(size_row)

        font_section.layout().addLayout(font_layout)
        style_layout.addWidget(font_section)

        # 颜色设置
        color_section = self._create_section("颜色")
        color_layout = QVBoxLayout()
        color_layout.setSpacing(DesignTokens.SPACE_SM)

        # 文字颜色
        text_color_row = QHBoxLayout()
        text_color_row.addWidget(QLabel("文字:"))
        self._text_color_btn = QPushButton()
        self._text_color_btn.setFixedSize(32, 32)
        self._text_color_btn.setStyleSheet(f"background: #FFFFFF; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
        self._text_color_btn.setCursor(Qt.PointingHandCursor)
        self._text_color_btn.clicked.connect(lambda: self._pick_color("text"))
        text_color_row.addWidget(self._text_color_btn)
        text_color_row.addStretch()
        color_layout.addLayout(text_color_row)

        # 描边颜色
        outline_row = QHBoxLayout()
        outline_row.addWidget(QLabel("描边:"))
        self._outline_color_btn = QPushButton()
        self._outline_color_btn.setFixedSize(32, 32)
        self._outline_color_btn.setStyleSheet(f"background: #000000; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
        self._outline_color_btn.setCursor(Qt.PointingHandCursor)
        self._outline_color_btn.clicked.connect(lambda: self._pick_color("outline"))
        outline_row.addWidget(self._outline_color_btn)
        outline_row.addStretch()
        color_layout.addLayout(outline_row)

        # 阴影颜色
        shadow_row = QHBoxLayout()
        shadow_row.addWidget(QLabel("阴影:"))
        self._shadow_color_btn = QPushButton()
        self._shadow_color_btn.setFixedSize(32, 32)
        self._shadow_color_btn.setStyleSheet(f"background: #000000; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
        self._shadow_color_btn.setCursor(Qt.PointingHandCursor)
        self._shadow_color_btn.clicked.connect(lambda: self._pick_color("shadow"))
        shadow_row.addWidget(self._shadow_color_btn)
        shadow_row.addStretch()
        color_layout.addLayout(shadow_row)

        color_section.layout().addLayout(color_layout)
        style_layout.addWidget(color_section)

        # 描边与阴影
        effect_section = self._create_section("效果")
        effect_layout = QVBoxLayout()
        effect_layout.setSpacing(DesignTokens.SPACE_SM)

        # 描边宽度
        outline_w_row = QHBoxLayout()
        outline_w_row.addWidget(QLabel("描边:"))
        self._outline_width = QSpinBox()
        self._outline_width.setStyleSheet(STYLES["spin"])
        self._outline_width.setRange(0, 5)
        self._outline_width.setValue(1)
        self._outline_width.valueChanged.connect(self._on_style_changed)
        outline_w_row.addWidget(self._outline_width)
        effect_layout.addLayout(outline_w_row)

        # 阴影偏移
        shadow_o_row = QHBoxLayout()
        shadow_o_row.addWidget(QLabel("阴影:"))
        self._shadow_offset = QSpinBox()
        self._shadow_offset.setStyleSheet(STYLES["spin"])
        self._shadow_offset.setRange(0, 10)
        self._shadow_offset.setValue(2)
        self._shadow_offset.valueChanged.connect(self._on_style_changed)
        shadow_o_row.addWidget(self._shadow_offset)
        effect_layout.addLayout(shadow_o_row)

        effect_section.layout().addLayout(effect_layout)
        style_layout.addWidget(effect_section)

        style_layout.addStretch()

        # 导出按钮
        export_btn = QPushButton("  📤  导出 / 烧录视频")
        export_btn.setStyleSheet(STYLES["primary_btn"])
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.setFixedHeight(48)
        export_btn.clicked.connect(self._on_export)
        style_layout.addWidget(export_btn)

        layout.addWidget(style_panel, 1)

        return page

    def _create_section(self, title: str) -> QFrame:
        """创建一个带标题的分组"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: {DesignTokens.BG_SECONDARY};
                border: 1px solid {DesignTokens.BORDER};
                border-radius: {DesignTokens.RADIUS_SM}px;
                padding: 12px;
            }}
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        label = QLabel(title)
        label.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY}; font-size: 13px; font-weight: bold;")
        layout.addWidget(label)

        return frame

    # ─────────────────────────────────────────
    #  状态切换
    # ─────────────────────────────────────────
    def _switch_to_setup(self):
        self._stack.setCurrentIndex(0)

    def _switch_to_processing(self):
        self._stack.setCurrentIndex(1)
        self._step_indicator.set_current(0)
        self._step_desc.setText("正在提取音频...")
        self._process_title.setText("正在处理视频...")

    def _switch_to_review(self):
        self._stack.setCurrentIndex(2)
        self._update_preview()

    # ─────────────────────────────────────────
    #  交互处理
    # ─────────────────────────────────────────
    def _on_file_dropped(self, path: str):
        """文件拖入"""
        if path.lower().endswith(('.mp4', '.mov', '.avi', '.mkv')):
            self._video_path = path
            self._video_path_label.setText(f"📁 {Path(path).name}")
            self._config_frame.setVisible(True)
            self._start_btn.setEnabled(True)

    def _browse_file(self):
        """浏览文件"""
        path, _ = QFileDialog.getOpenFileName(
            self, "选择视频文件", "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv)"
        )
        if path:
            self._on_file_dropped(path)

    def _on_start(self):
        """开始处理"""
        if not self._video_path:
            return

        self._switch_to_processing()

        # 启动后端处理流程
        self._start_backend_process()

    def _on_cancel(self):
        """取消处理"""
        self._switch_to_setup()

    def _start_backend_process(self):
        """启动后端处理流程（占位实现）"""
        # TODO: 对接后端 transcriber.py 和 AI API

        # 模拟处理流程
        self._process_timer = QTimer()
        self._current_step = 0
        self._process_timer.timeout.connect(self._simulate_step)
        self._process_timer.start(2000)  # 每2秒一个步骤

    def _simulate_step(self):
        """模拟处理步骤（占位）"""
        steps = [
            (0, "正在提取音频...", "FFmpeg 提取音频"),
            (1, "正在转录语音...", "Whisper 语音识别"),
            (2, "AI 语义重构中...", "MiMo LLM 优化"),
            (3, "生成字幕轴...", "生成 ASS 格式"),
        ]

        if self._current_step < len(steps):
            idx, title, desc = steps[self._current_step]
            self._step_indicator.set_current(idx)
            self._process_title.setText(title)
            self._step_desc.setText(desc)
            self._current_step += 1
        else:
            self._process_timer.stop()
            # 完成，切换到预览页面
            self._on_process_done()

    def _on_process_done(self):
        """处理完成"""
        # 生成示例字幕（占位）
        self._subtitles = [
            {'start': 0.0, 'end': 2.5, 'text': '欢迎使用智能字幕'},
            {'start': 2.5, 'end': 5.0, 'text': 'AI 自动识别语音'},
            {'start': 5.0, 'end': 7.5, 'text': '一键生成精准字幕'},
        ]

        self._switch_to_review()

    def _on_preview_mode_changed(self, mode):
        """预览模式切换"""
        if "竖版" in mode:
            self._preview_canvas.setFixedSize(270, 480)
            self._size_label.setText("9:16 (270×480)")
        else:
            self._preview_canvas.setFixedSize(480, 270)
            self._size_label.setText("16:9 (480×270)")
        self._update_preview()

    def _on_position_changed(self, x, y):
        """位置变化（拖拽）"""
        self._x_slider.setValue(x)
        self._y_slider.setValue(y)
        self._x_value.setText(f"{x}%")
        self._y_value.setText(f"{y}%")
        self._pos_label.setText(f"位置: ({x}%, {y}%)")
        self._current_style.pos_x = x
        self._current_style.pos_y = y
        self._update_preview()

    def _on_x_changed(self, value):
        self._x_value.setText(f"{value}%")
        self._preview_canvas.set_position(value, self._y_slider.value())
        self._current_style.pos_x = value
        self._pos_label.setText(f"位置: ({value}%, {self._y_slider.value()}%)")

    def _on_y_changed(self, value):
        self._y_value.setText(f"{value}%")
        self._preview_canvas.set_position(self._x_slider.value(), value)
        self._current_style.pos_y = value
        self._pos_label.setText(f"位置: ({self._x_slider.value()}%, {value}%)")
        self._update_preview()

    def _reset_position(self):
        self._x_slider.setValue(50)
        self._y_slider.setValue(90)

    def _pick_color(self, target):
        """选择颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            hex_color = color.name()
            if target == "text":
                self._text_color_btn.setStyleSheet(f"background: {hex_color}; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
                self._current_style.color = hex_color
            elif target == "outline":
                self._outline_color_btn.setStyleSheet(f"background: {hex_color}; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
                self._current_style.outline_color = hex_color
            elif target == "shadow":
                self._shadow_color_btn.setStyleSheet(f"background: {hex_color}; border: 2px solid {DesignTokens.BORDER}; border-radius: 6px;")
                self._current_style.shadow_color = hex_color
            self._update_preview()

    def _on_style_changed(self):
        """样式变化"""
        self._current_style.font_family = self._font_combo.currentText()
        self._current_style.font_size = self._font_size.value()
        self._current_style.outline_width = self._outline_width.value()
        self._current_style.shadow_offset = self._shadow_offset.value()
        self._update_preview()

    def _update_preview(self):
        """更新预览"""
        if self._subtitles:
            self._preview_canvas.set_subtitle(self._subtitles[0]['text'], self._current_style)
        else:
            self._preview_canvas.set_subtitle("", self._current_style)

    def _on_export(self):
        """导出/烧录"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QDialogButtonBox

        # 选择导出方式
        dialog = QDialog(self)
        dialog.setWindowTitle("导出选项")
        dialog.setMinimumWidth(300)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)

        label = QLabel("请选择导出方式：")
        label.setStyleSheet(f"color: {DesignTokens.TEXT_PRIMARY}; font-size: 14px;")
        layout.addWidget(label)

        # 导出字幕按钮
        export_srt_btn = QPushButton("  📄  导出字幕文件 (SRT/ASS)")
        export_srt_btn.setStyleSheet(STYLES["secondary_btn"])
        export_srt_btn.setCursor(Qt.PointingHandCursor)
        export_srt_btn.clicked.connect(lambda: (dialog.accept(), self._export_subtitle()))
        layout.addWidget(export_srt_btn)

        # 烧录视频按钮
        burn_btn = QPushButton("  🎬  烧录到视频")
        burn_btn.setStyleSheet(STYLES["primary_btn"])
        burn_btn.setCursor(Qt.PointingHandCursor)
        burn_btn.clicked.connect(lambda: (dialog.accept(), self._burn_to_video()))
        layout.addWidget(burn_btn)

        # 取消按钮
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet(STYLES["ghost_btn"])
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(dialog.reject)
        layout.addWidget(cancel_btn, alignment=Qt.AlignCenter)

        dialog.exec()

    def _export_subtitle(self):
        """导出字幕文件"""
        srt_path, _ = QFileDialog.getSaveFileName(
            self, "保存字幕文件", "", "SRT 文件 (*.srt);;ASS 文件 (*.ass)"
        )
        if srt_path:
            try:
                if srt_path.endswith('.ass'):
                    self._renderer.export_ass(self._subtitles, self._current_style, srt_path)
                else:
                    self._renderer.export_srt(self._subtitles, srt_path)

                from PySide6.QtWidgets import QMessageBox
                QMessageBox.information(self, "导出成功", f"字幕已保存到:\n{srt_path}")
            except Exception as e:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.critical(self, "导出失败", f"导出字幕失败:\n{str(e)}")

    def _burn_to_video(self):
        """烧录字幕到视频"""
        # 选择视频文件
        video_path, _ = QFileDialog.getOpenFileName(
            self, "选择视频文件", "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv)"
        )
        if not video_path:
            return

        # 选择输出路径
        output_path, _ = QFileDialog.getSaveFileName(
            self, "保存视频", "", "视频文件 (*.mp4)"
        )
        if not output_path:
            return

        # 导出 ASS 字幕到临时目录
        import tempfile
        temp_dir = Path(tempfile.gettempdir())
        ass_path = temp_dir / "subtitle_temp.ass"
        self._renderer.export_ass(self._subtitles, self._current_style, str(ass_path))

        # 显示进度对话框
        from PySide6.QtWidgets import QProgressDialog
        from PySide6.QtCore import QThread, Signal

        progress = QProgressDialog("正在烧录字幕...", "取消", 0, 0, self)
        progress.setWindowTitle("烧录视频")
        progress.setWindowModality(Qt.WindowModal)
        progress.show()

        class BurnThread(QThread):
            finished = Signal(bool, str)

            def __init__(self, video_path, ass_path, output_path):
                super().__init__()
                self.video_path = video_path
                self.ass_path = ass_path
                self.output_path = output_path

            def run(self):
                import subprocess
                try:
                    # 路径转义（Windows FFmpeg 兼容）
                    video_path_str = self.video_path.replace('\\', '/')
                    ass_path_str = str(self.ass_path).replace('\\', '/')
                    output_path_str = self.output_path.replace('\\', '/')

                    # 转义冒号
                    ass_path_escaped = ass_path_str.replace(':', '\\:')

                    cmd = [
                        'ffmpeg', '-y',
                        '-i', video_path_str,
                        '-vf', f"subtitles='{ass_path_escaped}'",
                        '-c:a', 'copy',
                        output_path_str,
                    ]

                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        encoding='utf-8',
                        errors='replace'
                    )

                    if result.returncode == 0:
                        self.finished.emit(True, self.output_path)
                    else:
                        error_msg = result.stderr[-500:] if result.stderr else "未知错误"
                        self.finished.emit(False, f"FFmpeg 错误:\n{error_msg}")

                except Exception as e:
                    self.finished.emit(False, str(e))

        def on_finished(success, msg):
            progress.close()

            from PySide6.QtWidgets import QMessageBox
            if success:
                QMessageBox.information(self, "完成", f"视频已烧录到:\n{msg}")
            else:
                QMessageBox.critical(self, "烧录失败", msg)

        self.burn_thread = BurnThread(video_path, str(ass_path), output_path)
        self.burn_thread.finished.connect(on_finished)
        self.burn_thread.start()

    # ─────────────────────────────────────────
    #  公共接口（供后端调用）
    # ─────────────────────────────────────────
    def update_process_step(self, step: int, title: str, desc: str):
        """后端更新处理步骤"""
        self._step_indicator.set_current(step)
        self._process_title.setText(title)
        self._step_desc.setText(desc)

    def on_process_complete(self, subtitles: list):
        """后端处理完成"""
        self._subtitles = subtitles
        self._switch_to_review()

    def on_process_error(self, error: str):
        """后端处理失败"""
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(self, "处理失败", error)
        self._switch_to_setup()
