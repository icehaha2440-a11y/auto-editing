"""设置页面：API Key、模型路径、输出参数配置"""
import json
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QFileDialog,
    QMessageBox, QGroupBox, QFormLayout, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from ..utils.model_manager import get_model_status


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._config_path = self._find_config()
        self._setup_ui()
        self._load_config()

    def _find_config(self):
        """查找config.json"""
        candidates = [
            Path(__file__).parent.parent.parent / "config.json",
            Path.home() / ".smart-edit" / "config.json",
        ]
        for p in candidates:
            if p.exists():
                return str(p)
        return str(Path(__file__).parent.parent.parent / "config.json")

    def _setup_ui(self):
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        # 标题
        title = QLabel("设置")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setStyleSheet("color: #333;")
        layout.addWidget(title)

        # === 内置大模型配置 ===
        llm_group = self._make_group("内置大模型配置 (用于字幕对齐等AI功能)")
        llm_form = QFormLayout()
        llm_form.setSpacing(12)

        self.llm_api_key = QLineEdit()
        self.llm_api_key.setPlaceholderText("输入大模型 API Key")
        self.llm_api_key.setEchoMode(QLineEdit.Password)
        llm_form.addRow("API Key:", self.llm_api_key)

        self.llm_base_url = QLineEdit()
        self.llm_base_url.setPlaceholderText("https://api.xiaomimimo.com/v1")
        llm_form.addRow("Base URL:", self.llm_base_url)

        self.llm_model = QComboBox()
        self.llm_model.setEditable(True)
        self.llm_model.addItems(["mimo-v2.5", "mimo-v2.5-turbo", "gpt-4o", "gpt-4o-mini"])
        llm_form.addRow("模型:", self.llm_model)

        llm_group.setLayout(llm_form)
        layout.addWidget(llm_group)

        # === 小米 TTS 配置 ===
        tts_group = self._make_group("小米 TTS 语音合成配置")
        tts_form = QFormLayout()
        tts_form.setSpacing(12)

        self.tts_api_key = QLineEdit()
        self.tts_api_key.setPlaceholderText("TTS API Key")
        self.tts_api_key.setEchoMode(QLineEdit.Password)
        tts_form.addRow("API Key:", self.tts_api_key)

        self.tts_base_url = QLineEdit()
        self.tts_base_url.setPlaceholderText("https://token-plan-cn.xiaomimimo.com/v1")
        tts_form.addRow("Base URL:", self.tts_base_url)

        tts_group.setLayout(tts_form)
        layout.addWidget(tts_group)

        # === 小米分析配置 ===
        analysis_group = self._make_group("小米视频分析配置")
        analysis_form = QFormLayout()
        analysis_form.setSpacing(12)

        self.analysis_api_key = QLineEdit()
        self.analysis_api_key.setPlaceholderText("分析 API Key")
        self.analysis_api_key.setEchoMode(QLineEdit.Password)
        analysis_form.addRow("API Key:", self.analysis_api_key)

        self.analysis_api_url = QLineEdit()
        self.analysis_api_url.setPlaceholderText("https://token-plan-cn.xiaomimimo.com/v1")
        analysis_form.addRow("Base URL:", self.analysis_api_url)

        self.analysis_backend = QComboBox()
        self.analysis_backend.addItems(["mimo", "local", "auto"])
        analysis_form.addRow("分析后端:", self.analysis_backend)

        analysis_group.setLayout(analysis_form)
        layout.addWidget(analysis_group)

        # === 模型配置 ===
        model_group = self._make_group("模型配置")
        model_form = QFormLayout()
        model_form.setSpacing(12)

        self.whisper_model = QComboBox()
        self.whisper_model.addItems(["tiny", "base", "small", "medium", "large"])
        self.whisper_model.setCurrentText("medium")
        model_form.addRow("Whisper 模型:", self.whisper_model)

        self.whisper_lang = QLineEdit("zh")
        model_form.addRow("Whisper 语言:", self.whisper_lang)

        self.embedding_model = QLineEdit()
        self.embedding_model.setPlaceholderText("shibing624/text2vec-base-chinese")
        model_form.addRow("Embedding 模型:", self.embedding_model)

        model_group.setLayout(model_form)
        layout.addWidget(model_group)

        # === 模型状态 ===
        status_group = self._make_group("模型状态")
        status_layout = QHBoxLayout()
        status_layout.setSpacing(24)

        model_status = get_model_status()
        for name, ready in model_status.items():
            item = QLabel()
            icon = "✅" if ready else "❌"
            item.setText(f"{icon} {name}")
            item.setStyleSheet("font-size: 13px;")
            status_layout.addWidget(item)

        status_layout.addStretch()
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        # === 输出配置 ===
        output_group = self._make_group("输出配置")
        output_form = QFormLayout()
        output_form.setSpacing(12)

        self.output_fps = QSpinBox()
        self.output_fps.setRange(15, 60)
        self.output_fps.setValue(30)
        output_form.addRow("输出帧率:", self.output_fps)

        self.default_seg_dur = QDoubleSpinBox()
        self.default_seg_dur.setRange(1.0, 15.0)
        self.default_seg_dur.setValue(4.0)
        self.default_seg_dur.setSuffix(" 秒")
        output_form.addRow("默认片段时长:", self.default_seg_dur)

        self.stability_threshold = QDoubleSpinBox()
        self.stability_threshold.setRange(0.0, 1.0)
        self.stability_threshold.setSingleStep(0.1)
        self.stability_threshold.setValue(0.5)
        output_form.addRow("稳定性阈值:", self.stability_threshold)

        output_group.setLayout(output_form)
        layout.addWidget(output_group)

        # === 路径配置 ===
        path_group = self._make_group("路径配置")
        path_form = QFormLayout()
        path_form.setSpacing(12)

        # 数据目录
        db_row = QHBoxLayout()
        self.db_path = QLineEdit()
        self.db_path.setPlaceholderText(str(Path.home() / ".smart-edit" / "chromadb"))
        db_row.addWidget(self.db_path, 1)
        db_browse = QPushButton("浏览")
        db_browse.clicked.connect(lambda: self._browse_folder(self.db_path))
        db_row.addWidget(db_browse)
        path_form.addRow("数据目录:", db_row)

        # 临时目录
        tmp_row = QHBoxLayout()
        self.temp_dir = QLineEdit()
        self.temp_dir.setPlaceholderText("D:/视频/临时压缩")
        tmp_row.addWidget(self.temp_dir, 1)
        tmp_browse = QPushButton("浏览")
        tmp_browse.clicked.connect(lambda: self._browse_folder(self.temp_dir))
        tmp_row.addWidget(tmp_browse)
        path_form.addRow("临时目录:", tmp_row)

        path_group.setLayout(path_form)
        layout.addWidget(path_group)

        # === 操作按钮 ===
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        reset_btn = QPushButton("恢复默认")
        reset_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        reset_btn.clicked.connect(self._load_config)
        btn_layout.addWidget(reset_btn)

        save_btn = QPushButton("保存设置")
        save_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 32px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background: #1557b0; }
        """)
        save_btn.clicked.connect(self._save_config)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()

        scroll.setWidget(container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _make_group(self, title):
        group = QGroupBox(title)
        group.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        group.setStyleSheet("""
            QGroupBox {
                background: white;
                border: 1px solid #e0e0e0;
                border-radius: 12px;
                padding: 20px 16px 16px 16px;
                margin-top: 12px;
                font-size: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px;
            }
        """)
        return group

    def _browse_folder(self, line_edit):
        path = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if path:
            line_edit.setText(path)

    def _load_config(self):
        """从config.json加载配置"""
        try:
            if Path(self._config_path).exists():
                with open(self._config_path, encoding="utf-8") as f:
                    cfg = json.load(f)
            else:
                cfg = {}

            # 内置大模型配置
            llm_cfg = cfg.get("llm", {})
            self.llm_api_key.setText(llm_cfg.get("api_key", ""))
            self.llm_base_url.setText(llm_cfg.get("base_url", "https://api.xiaomimimo.com/v1"))
            self.llm_model.setCurrentText(llm_cfg.get("model", "mimo-v2.5"))

            # 小米 TTS 配置
            tts_cfg = cfg.get("tts", {})
            self.tts_api_key.setText(tts_cfg.get("api_key", ""))
            self.tts_base_url.setText(tts_cfg.get("base_url", ""))

            # 小米分析配置
            analysis_cfg = cfg.get("analysis", {})
            self.analysis_api_key.setText(analysis_cfg.get("api_key", ""))
            self.analysis_api_url.setText(analysis_cfg.get("base_url", ""))
            self.analysis_backend.setCurrentText(analysis_cfg.get("backend", "mimo"))

            # 旧格式兼容
            keys = cfg.get("mimo_api_keys", [])
            if not tts_cfg and len(keys) > 0:
                self.tts_api_key.setText(keys[0].get("key", ""))
                self.tts_base_url.setText(keys[0].get("base_url", ""))
            if not analysis_cfg and len(keys) > 0:
                self.analysis_api_key.setText(keys[0].get("key", ""))
                self.analysis_api_url.setText(keys[0].get("base_url", ""))

            self.whisper_model.setCurrentText(cfg.get("whisper_model", "medium"))
            self.whisper_lang.setText(cfg.get("whisper_language", "zh"))
            self.embedding_model.setText(cfg.get("embedding_model", ""))
            self.output_fps.setValue(cfg.get("output_fps", 30))
            self.default_seg_dur.setValue(cfg.get("default_segment_duration", 4.0))
            self.stability_threshold.setValue(cfg.get("stability_threshold", 0.5))
            self.db_path.setText(cfg.get("db_path", ""))
            self.temp_dir.setText(cfg.get("temp_dir", ""))
        except Exception as e:
            QMessageBox.warning(self, "加载配置失败", str(e))

    def _save_config(self):
        """保存配置到config.json"""
        cfg = {
            "whisper_model": self.whisper_model.currentText(),
            "whisper_language": self.whisper_lang.text(),
            "output_fps": self.output_fps.value(),
            "default_segment_duration": self.default_seg_dur.value(),
            "stability_threshold": self.stability_threshold.value(),
        }

        # 内置大模型配置
        llm_cfg = {}
        if self.llm_api_key.text().strip():
            llm_cfg["api_key"] = self.llm_api_key.text().strip()
        if self.llm_base_url.text().strip():
            llm_cfg["base_url"] = self.llm_base_url.text().strip()
        else:
            llm_cfg["base_url"] = "https://api.xiaomimimo.com/v1"
        llm_cfg["model"] = self.llm_model.currentText()
        cfg["llm"] = llm_cfg

        # 小米 TTS 配置
        tts_cfg = {}
        if self.tts_api_key.text().strip():
            tts_cfg["api_key"] = self.tts_api_key.text().strip()
        if self.tts_base_url.text().strip():
            tts_cfg["base_url"] = self.tts_base_url.text().strip()
        cfg["tts"] = tts_cfg

        # 小米分析配置
        analysis_cfg = {}
        if self.analysis_api_key.text().strip():
            analysis_cfg["api_key"] = self.analysis_api_key.text().strip()
        if self.analysis_api_url.text().strip():
            analysis_cfg["base_url"] = self.analysis_api_url.text().strip()
        analysis_cfg["backend"] = self.analysis_backend.currentText()
        cfg["analysis"] = analysis_cfg

        if self.embedding_model.text().strip():
            cfg["embedding_model"] = self.embedding_model.text().strip()
        if self.db_path.text().strip():
            cfg["db_path"] = self.db_path.text().strip()
        if self.temp_dir.text().strip():
            cfg["temp_dir"] = self.temp_dir.text().strip()

        try:
            with open(self._config_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
            QMessageBox.information(self, "保存成功", f"配置已保存到:\n{self._config_path}")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))
