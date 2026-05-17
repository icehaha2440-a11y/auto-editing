"""音频转录 + 文案编辑页面"""
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTextEdit, QFileDialog, QMessageBox, QSplitter
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from ..utils.worker import Worker
from ..utils.config_helper import load_config, ensure_smart_edit_path
from ..widgets.progress_dialog import ProgressDialog


class TranscriptPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._audio_path = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # 标题
        title = QLabel("音频转录 & 文案编辑")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setStyleSheet("color: #333;")
        layout.addWidget(title)

        desc = QLabel("上传音频文件，Whisper自动转录为文案，可手动编辑后用于视频合成")
        desc.setStyleSheet("color: #666; font-size: 13px;")
        layout.addWidget(desc)

        # 音频选择区
        audio_frame = QFrame()
        audio_frame.setStyleSheet("""
            QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; }
        """)
        audio_layout = QHBoxLayout(audio_frame)

        self.audio_label = QLabel("未选择音频文件")
        self.audio_label.setStyleSheet("color: #666; font-size: 13px;")
        audio_layout.addWidget(self.audio_label, 1)

        self.select_audio_btn = QPushButton("选择音频文件")
        self.select_audio_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 13px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        self.select_audio_btn.clicked.connect(self._select_audio)
        audio_layout.addWidget(self.select_audio_btn)

        self.transcribe_btn = QPushButton("Whisper 转录")
        self.transcribe_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 24px;
                font-size: 13px;
            }
            QPushButton:hover { background: #1557b0; }
            QPushButton:disabled { background: #ccc; }
        """)
        self.transcribe_btn.setEnabled(False)
        self.transcribe_btn.clicked.connect(self._on_transcribe)
        audio_layout.addWidget(self.transcribe_btn)

        layout.addWidget(audio_frame)

        # 分割器：原文 vs 编辑后
        splitter = QSplitter(Qt.Horizontal)

        # 左侧：Whisper原文
        left = QFrame()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        left_header = QLabel("Whisper 转录原文")
        left_header.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        left_header.setStyleSheet("color: #333; padding: 4px;")
        left_layout.addWidget(left_header)

        self.original_text = QTextEdit()
        self.original_text.setReadOnly(True)
        self.original_text.setPlaceholderText("点击\"Whisper 转录\"按钮开始转录...")
        self.original_text.setStyleSheet("""
            QTextEdit {
                background: #fafafa;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 12px;
                font-size: 13px;
                line-height: 1.6;
            }
        """)
        left_layout.addWidget(self.original_text, 1)
        splitter.addWidget(left)

        # 右侧：可编辑文案
        right = QFrame()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        right_header_layout = QHBoxLayout()
        right_header = QLabel("编辑文案 (可修改)")
        right_header.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        right_header.setStyleSheet("color: #333; padding: 4px;")
        right_header_layout.addWidget(right_header)
        right_header_layout.addStretch()

        copy_btn = QPushButton("复制原文 →")
        copy_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 4px 12px;
                font-size: 11px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        copy_btn.clicked.connect(self._copy_original)
        right_header_layout.addWidget(copy_btn)
        right_layout.addLayout(right_header_layout)

        self.edited_text = QTextEdit()
        self.edited_text.setPlaceholderText("在这里编辑文案，每行一句。可手动调整分句、修改错别字...")
        self.edited_text.setStyleSheet("""
            QTextEdit {
                background: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 12px;
                font-size: 13px;
                line-height: 1.6;
            }
            QTextEdit:focus { border-color: #1a73e8; }
        """)
        right_layout.addWidget(self.edited_text, 1)
        splitter.addWidget(right)

        splitter.setSizes([400, 400])
        layout.addWidget(splitter, 1)

        # 底部操作
        bottom = QHBoxLayout()
        bottom.addStretch()

        self.send_to_compose_btn = QPushButton("发送到自动合成 →")
        self.send_to_compose_btn.setEnabled(False)
        self.send_to_compose_btn.setStyleSheet("""
            QPushButton {
                background: #34a853;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
            }
            QPushButton:hover { background: #2d8f47; }
            QPushButton:disabled { background: #ccc; }
        """)
        self.send_to_compose_btn.clicked.connect(self._send_to_compose)
        bottom.addWidget(self.send_to_compose_btn)

        layout.addLayout(bottom)

    def _select_audio(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择音频文件", "",
            "音频文件 (*.mp3 *.wav *.m4a *.aac *.ogg);;所有文件 (*)"
        )
        if path:
            self._audio_path = path
            name = Path(path).name
            self.audio_label.setText(f"已选择: {name}")
            self.audio_label.setStyleSheet("color: #333; font-size: 13px; font-weight: bold;")
            self.transcribe_btn.setEnabled(True)

    def _on_transcribe(self):
        if not self._audio_path:
            return

        self.transcribe_btn.setEnabled(False)
        self.progress = ProgressDialog("Whisper转录中...")
        self.progress.show()

        def do_transcribe():
            ensure_smart_edit_path()
            from smart_edit.transcriber import AudioTranscriber

            config = load_config()
            transcriber = AudioTranscriber(config)
            return transcriber.transcribe(self._audio_path)

        self.worker = Worker(do_transcribe)
        self.worker.finished.connect(self._on_transcribe_done)
        self.worker.error.connect(self._on_transcribe_error)
        self.worker.start()

    def _on_transcribe_done(self, result):
        self.transcribe_btn.setEnabled(True)
        self.progress.set_finished("转录完成")

        text = result.full_text if hasattr(result, "full_text") else str(result)
        self.original_text.setPlainText(text)
        self.edited_text.setPlainText(text)
        self.send_to_compose_btn.setEnabled(True)

    def _on_transcribe_error(self, msg):
        self.transcribe_btn.setEnabled(True)
        self.progress.set_finished("转录失败")
        QMessageBox.critical(self, "转录失败", msg)

    def _copy_original(self):
        self.edited_text.setPlainText(self.original_text.toPlainText())

    def _send_to_compose(self):
        """将文案发送到合成页面"""
        text = self.edited_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "提示", "文案为空，请先转录或编辑文案")
            return

        # 找到合成页面并设置文案
        main_window = self.window()
        if hasattr(main_window, "stack"):
            compose_page = main_window.pages[3]  # 合成页面索引
            if hasattr(compose_page, "set_script_text"):
                compose_page.set_script_text(text)
                compose_page.set_audio_path(self._audio_path)
                # 切换到合成页面
                main_window.stack.setCurrentIndex(3)
                main_window.nav_buttons[3].setChecked(True)
                for i, btn in enumerate(main_window.nav_buttons):
                    btn.setChecked(i == 3)

    def get_script_text(self):
        return self.edited_text.toPlainText().strip()
