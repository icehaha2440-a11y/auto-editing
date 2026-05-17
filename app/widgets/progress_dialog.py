"""进度条对话框：显示后台任务进度"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QProgressBar, QPushButton, QTextEdit
)
from PySide6.QtCore import Qt


class ProgressDialog(QDialog):
    def __init__(self, title="处理中...", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(450)
        self.setMinimumHeight(200)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)

        self.label = QLabel("准备中...")
        self.label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(self.label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 5px;
                text-align: center;
                height: 22px;
                font-size: 12px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4A90D9, stop:1 #67B8DE);
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.progress_bar)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(120)
        self.log.setStyleSheet("background: #1e1e1e; color: #d4d4d4; font-family: Consolas; font-size: 11px;")
        layout.addWidget(self.log)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        layout.addWidget(self.cancel_btn, alignment=Qt.AlignRight)

    def update_progress(self, value, text=""):
        self.progress_bar.setValue(value)
        if text:
            self.label.setText(text)
            self.log.append(text)

    def set_finished(self, text="完成"):
        self.label.setText(text)
        self.progress_bar.setValue(100)
        self.cancel_btn.setText("关闭")
