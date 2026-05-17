"""TTS 语音合成页面"""
import os
import tempfile
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QComboBox, QPushButton, QGroupBox, QFormLayout, QSlider,
    QFileDialog, QProgressBar, QTabWidget, QLineEdit, QSpinBox,
    QDoubleSpinBox, QCheckBox, QScrollArea, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtGui import QFont

from ..utils.tts_manager import TTSManager, PRESET_VOICES, STYLE_TAGS
from ..utils.worker import Worker

# 颜色常量
COLORS = {
    "text": "#1F2937",
    "text_secondary": "#6B7280",
    "text_muted": "#9CA3AF",
    "primary": "#3A86FF",
    "border": "#E5E7EB",
}


class TTSPage(QWidget):
    """TTS 语音合成页面"""

    # 信号：音频生成完成，发送到后续流程
    audio_generated = Signal(str)  # 音频文件路径

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tts_manager = TTSManager()
        self.current_audio_path = None
        self.original_audio_path = None  # 保存原始音频路径
        self.media_player = None
        self.audio_output = None
        self._init_ui()

    def _init_ui(self):
        """初始化界面"""
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(24)

        # 左侧：文案输入和设置
        left_panel = self._create_left_panel()
        main_layout.addWidget(left_panel, 1)

        # 右侧：预览和控制
        right_panel = self._create_right_panel()
        main_layout.addWidget(right_panel, 1)

    def _create_left_panel(self) -> QWidget:
        """创建左侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(16)

        # 文案输入
        text_group = QGroupBox("文案输入")
        text_layout = QVBoxLayout(text_group)

        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("输入要合成的文案...\n\n支持音频标签控制：\n（紧张）呼……冷静，冷静。\n（小声）哎呀，领带歪没歪？")
        self.text_input.setMinimumHeight(200)
        self.text_input.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }
        """)
        text_layout.addWidget(self.text_input)

        # 字数统计
        self.char_count = QLabel("字数: 0")
        self.char_count.setStyleSheet("color: #999; font-size: 12px;")
        text_layout.addWidget(self.char_count)

        self.text_input.textChanged.connect(self._update_char_count)
        layout.addWidget(text_group)

        # 音色选择
        voice_group = QGroupBox("音色选择")
        voice_layout = QVBoxLayout(voice_group)

        # 音色类型选择
        voice_type_layout = QHBoxLayout()
        voice_type_layout.addWidget(QLabel("音色类型:"))
        self.voice_type = QComboBox()
        self.voice_type.addItems(["预置音色", "音色克隆", "音色设计"])
        self.voice_type.currentIndexChanged.connect(self._on_voice_type_changed)
        voice_type_layout.addWidget(self.voice_type)
        voice_layout.addLayout(voice_type_layout)

        # 预置音色选择
        self.voice_stack = QStackedWidget()

        # 预置音色面板
        preset_panel = QWidget()
        preset_layout = QFormLayout(preset_panel)
        self.preset_voice = QComboBox()
        for voice in PRESET_VOICES:
            self.preset_voice.addItem(
                f"{voice['name']} ({voice['gender']} - {voice['style']})",
                voice['id']
            )
        preset_layout.addRow("选择音色:", self.preset_voice)
        self.voice_stack.addWidget(preset_panel)

        # 音色克隆面板
        clone_panel = QWidget()
        clone_layout = QFormLayout(clone_panel)
        self.voice_file_path = QLineEdit()
        self.voice_file_path.setPlaceholderText("选择音色样本文件...")
        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self._browse_voice_file)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.voice_file_path)
        file_layout.addWidget(browse_btn)
        clone_layout.addRow("音色样本:", file_layout)
        self.voice_stack.addWidget(clone_panel)

        # 音色设计面板
        design_panel = QWidget()
        design_layout = QFormLayout(design_panel)
        self.voice_design_desc = QTextEdit()
        self.voice_design_desc.setPlaceholderText("描述你想要的音色...\n\n例如：中年男性，节奏极快，情绪高亢，拍卖师风格。吐字连珠，带抑扬顿挫与紧迫感。")
        self.voice_design_desc.setMaximumHeight(100)
        design_layout.addRow("音色描述:", self.voice_design_desc)
        self.voice_stack.addWidget(design_panel)

        voice_layout.addWidget(self.voice_stack)
        layout.addWidget(voice_group)

        # 风格控制
        style_group = QGroupBox("风格控制（可选）")
        style_layout = QVBoxLayout(style_group)

        # 自然语言控制
        self.context_input = QTextEdit()
        self.context_input.setPlaceholderText("用自然语言描述想要的风格...\n\n例如：用温柔的语气，语速稍慢\n\n或使用导演模式：\n角色：...\n场景：...\n指导：...")
        self.context_input.setMaximumHeight(100)
        style_layout.addWidget(self.context_input)

        # 快速风格标签
        tags_label = QLabel("快速标签（点击添加）:")
        style_layout.addWidget(tags_label)

        tags_scroll = QScrollArea()
        tags_scroll.setMaximumHeight(120)
        tags_widget = QWidget()
        tags_layout = QVBoxLayout(tags_widget)

        for category, tags in STYLE_TAGS.items():
            cat_layout = QHBoxLayout()
            cat_label = QLabel(f"{category}:")
            cat_label.setStyleSheet("font-weight: bold; min-width: 60px;")
            cat_layout.addWidget(cat_label)

            for tag in tags:
                btn = QPushButton(tag)
                btn.setMaximumHeight(28)
                btn.setStyleSheet("""
                    QPushButton {
                        background: #f0f0f0;
                        border: 1px solid #ddd;
                        border-radius: 4px;
                        padding: 2px 8px;
                        font-size: 12px;
                    }
                    QPushButton:hover {
                        background: #e0e0e0;
                    }
                """)
                btn.clicked.connect(lambda checked, t=tag: self._add_style_tag(t))
                cat_layout.addWidget(btn)

            cat_layout.addStretch()
            tags_layout.addLayout(cat_layout)

        tags_scroll.setWidget(tags_widget)
        style_layout.addWidget(tags_scroll)

        layout.addWidget(style_group)

        # 生成按钮
        self.generate_btn = QPushButton("生成语音")
        self.generate_btn.setFixedHeight(48)
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #1557b0;
            }
            QPushButton:disabled {
                background: #ccc;
            }
        """)
        self.generate_btn.clicked.connect(self._generate_audio)
        layout.addWidget(self.generate_btn)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        return panel

    def _create_right_panel(self) -> QWidget:
        """创建右侧面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(16)

        # 音频预览
        preview_group = QGroupBox("音频预览")
        preview_layout = QVBoxLayout(preview_group)

        # 音频信息
        self.audio_info = QLabel("未生成音频")
        self.audio_info.setStyleSheet("color: #666; font-size: 14px;")
        preview_layout.addWidget(self.audio_info)

        # 播放控制
        control_layout = QHBoxLayout()

        self.play_btn = QPushButton("播放")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(self._toggle_play)
        control_layout.addWidget(self.play_btn)

        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_play)
        control_layout.addWidget(self.stop_btn)

        preview_layout.addLayout(control_layout)

        # 音频位置滑块
        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setEnabled(False)
        self.position_slider.sliderMoved.connect(self._seek_position)
        preview_layout.addWidget(self.position_slider)

        layout.addWidget(preview_group)

        # 音频编辑
        edit_group = QGroupBox("音频编辑")
        edit_layout = QFormLayout(edit_group)

        # 加速
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.5, 3.0)
        self.speed_spin.setValue(1.0)
        self.speed_spin.setSingleStep(0.1)
        self.speed_spin.setSuffix("x")
        edit_layout.addRow("播放速度:", self.speed_spin)

        # 不改变音调选项
        self.preserve_pitch = QCheckBox("保持原音调（推荐）")
        self.preserve_pitch.setChecked(True)
        self.preserve_pitch.setToolTip("使用 atempo 滤镜变速，不改变音调")
        self.preserve_pitch.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        edit_layout.addRow(self.preserve_pitch)

        speed_btn = QPushButton("应用变速")
        speed_btn.clicked.connect(self._apply_speed)
        edit_layout.addRow(speed_btn)

        # 裁剪
        self.start_time = QDoubleSpinBox()
        self.start_time.setRange(0, 9999)
        self.start_time.setSuffix(" 秒")
        edit_layout.addRow("开始时间:", self.start_time)

        self.end_time = QDoubleSpinBox()
        self.end_time.setRange(0, 9999)
        self.end_time.setSuffix(" 秒")
        edit_layout.addRow("结束时间:", self.end_time)

        trim_btn = QPushButton("裁剪音频")
        trim_btn.clicked.connect(self._trim_audio)
        edit_layout.addRow(trim_btn)

        layout.addWidget(edit_group)

        # 输出位置
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)

        output_dir_layout = QHBoxLayout()
        output_dir_layout.addWidget(QLabel("输出目录:"))

        self.output_dir = QLineEdit()
        self.output_dir.setText(str(Path.home() / ".smart-edit" / "output"))
        self.output_dir.setReadOnly(True)
        output_dir_layout.addWidget(self.output_dir)

        browse_output_btn = QPushButton("浏览")
        browse_output_btn.setFixedWidth(60)
        browse_output_btn.clicked.connect(self._browse_output_dir)
        output_dir_layout.addWidget(browse_output_btn)

        output_layout.addLayout(output_dir_layout)

        # 输出文件名
        output_name_layout = QHBoxLayout()
        output_name_layout.addWidget(QLabel("文件名:"))

        self.output_name = QLineEdit()
        self.output_name.setPlaceholderText("留空则自动生成")
        output_name_layout.addWidget(self.output_name)

        output_layout.addLayout(output_name_layout)

        layout.addWidget(output_group)

        # 操作按钮
        actions_layout = QHBoxLayout()

        save_btn = QPushButton("保存音频")
        save_btn.clicked.connect(self._save_audio)
        actions_layout.addWidget(save_btn)

        send_btn = QPushButton("发送到视频合成")
        send_btn.setStyleSheet("""
            QPushButton {
                background: #34a853;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background: #2d8e47;
            }
        """)
        send_btn.clicked.connect(self._send_to_compose)
        actions_layout.addWidget(send_btn)

        layout.addLayout(actions_layout)

        layout.addStretch()

        return panel

    def _update_char_count(self):
        """更新字数统计"""
        text = self.text_input.toPlainText()
        self.char_count.setText(f"字数: {len(text)}")

    def _on_voice_type_changed(self, index: int):
        """切换音色类型"""
        self.voice_stack.setCurrentIndex(index)

    def _browse_voice_file(self):
        """浏览音色样本文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择音色样本文件",
            "", "音频文件 (*.mp3 *.wav)"
        )
        if file_path:
            self.voice_file_path.setText(file_path)

    def _add_style_tag(self, tag: str):
        """添加风格标签"""
        current_text = self.context_input.toPlainText()
        if current_text:
            self.context_input.setPlainText(f"{current_text}，{tag}")
        else:
            self.context_input.setPlainText(tag)

    def _generate_audio(self):
        """生成音频"""
        text = self.text_input.toPlainText().strip()
        if not text:
            return

        self.generate_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度

        # 在后台线程执行
        self.worker = Worker(self._do_generate, text)
        self.worker.finished.connect(self._on_generate_finished)
        self.worker.error.connect(self._on_generate_error)
        self.worker.start()

    def _do_generate(self, text: str) -> str:
        """执行生成（后台线程）"""
        voice_type = self.voice_type.currentIndex()
        context = self.context_input.toPlainText().strip() or None

        if voice_type == 0:  # 预置音色
            voice = self.preset_voice.currentData()
            return self.tts_manager.synthesize(text, voice, context)
        elif voice_type == 1:  # 音色克隆
            voice_file = self.voice_file_path.text()
            if not voice_file:
                raise Exception("请选择音色样本文件")
            return self.tts_manager.synthesize_voiceclone(text, voice_file, context)
        else:  # 音色设计
            design_desc = self.voice_design_desc.toPlainText().strip()
            if not design_desc:
                raise Exception("请输入音色描述")
            return self.tts_manager.synthesize_voicedesign(text, design_desc)

    def _on_generate_finished(self, audio_path: str):
        """生成完成"""
        self.current_audio_path = audio_path
        self.original_audio_path = audio_path  # 保存原始路径
        self.generate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        # 更新音频信息
        self.audio_info.setText(f"已生成: {Path(audio_path).name}")

        # 启用播放控件
        self.play_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.position_slider.setEnabled(True)

        # 初始化媒体播放器
        self._init_media_player(audio_path)

    def _on_generate_error(self, error: str):
        """生成失败"""
        self.generate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.audio_info.setText(f"生成失败: {error}")

    def _init_media_player(self, audio_path: str):
        """初始化媒体播放器"""
        if self.media_player:
            self.media_player.stop()

        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setSource(QUrl.fromLocalFile(audio_path))

        self.media_player.positionChanged.connect(self._update_position)
        self.media_player.durationChanged.connect(self._update_duration)

    def _toggle_play(self):
        """切换播放/暂停"""
        if not self.media_player:
            return

        if self.media_player.playbackState() == QMediaPlayer.PlayingState:
            self.media_player.pause()
            self.play_btn.setText("播放")
        else:
            self.media_player.play()
            self.play_btn.setText("暂停")

    def _stop_play(self):
        """停止播放"""
        if self.media_player:
            self.media_player.stop()
            self.play_btn.setText("播放")

    def _seek_position(self, position: int):
        """跳转位置"""
        if self.media_player:
            self.media_player.setPosition(position)

    def _update_position(self, position: int):
        """更新播放位置"""
        self.position_slider.setValue(position)

    def _update_duration(self, duration: int):
        """更新音频时长"""
        self.position_slider.setRange(0, duration)

    def _apply_speed(self):
        """应用变速"""
        if not self.current_audio_path or not self.original_audio_path:
            return

        speed = self.speed_spin.value()
        preserve = self.preserve_pitch.isChecked()

        try:
            if speed == 1.0:
                # 恢复到原始音频
                self.current_audio_path = self.original_audio_path
                self._init_media_player(self.original_audio_path)
                self.audio_info.setText("已恢复原速")
            else:
                output_path = tempfile.mktemp(suffix=".wav")
                self.tts_manager.speed_up_audio(
                    self.original_audio_path,  # 始终基于原始音频变速
                    output_path,
                    speed,
                    preserve_pitch=preserve,
                )
                self.current_audio_path = output_path
                self._init_media_player(output_path)
                self.audio_info.setText(f"已变速 {speed}x{'（音调不变）' if preserve else ''}")
        except Exception as e:
            self.audio_info.setText(f"变速失败: {e}")

    def _trim_audio(self):
        """裁剪音频"""
        if not self.current_audio_path:
            return

        start = self.start_time.value()
        end = self.end_time.value()

        if end <= start:
            return

        output_path = tempfile.mktemp(suffix=".wav")
        try:
            self.tts_manager.trim_audio(
                self.current_audio_path, output_path, start, end
            )
            self.current_audio_path = output_path
            self._init_media_player(output_path)
            self.audio_info.setText("已裁剪")
        except Exception as e:
            self.audio_info.setText(f"裁剪失败: {e}")

    def _browse_output_dir(self):
        """浏览输出目录"""
        dir_path = QFileDialog.getExistingDirectory(
            self, "选择输出目录",
            self.output_dir.text()
        )
        if dir_path:
            self.output_dir.setText(dir_path)

    def _save_audio(self):
        """保存音频"""
        if not self.current_audio_path:
            return

        # 确定输出路径
        output_dir = Path(self.output_dir.text())
        output_dir.mkdir(parents=True, exist_ok=True)

        # 确定文件名
        custom_name = self.output_name.text().strip()
        if custom_name:
            if not custom_name.endswith('.wav'):
                custom_name += '.wav'
            save_path = output_dir / custom_name
        else:
            # 自动生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = output_dir / f"tts_{timestamp}.wav"

        import shutil
        shutil.copy2(self.current_audio_path, save_path)
        self.audio_info.setText(f"已保存: {save_path.name}")

    def _send_to_compose(self):
        """发送到视频合成"""
        if self.current_audio_path:
            self.audio_generated.emit(self.current_audio_path)


# 需要导入 QStackedWidget
from PySide6.QtWidgets import QStackedWidget
