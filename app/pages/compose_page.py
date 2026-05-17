"""自动合成视频页面：选音频+文案 → 匹配素材 → 合成视频"""
import sys
import re
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTextEdit, QFileDialog, QMessageBox, QComboBox, QSpinBox, QDoubleSpinBox,
    QSplitter, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from ..utils.worker import Worker
from ..utils.config_helper import load_config, ensure_smart_edit_path
from ..widgets.progress_dialog import ProgressDialog


class ComposePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._audio_path = None
        self._matched_clips = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # 标题
        title = QLabel("自动合成视频")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setStyleSheet("color: #333;")
        layout.addWidget(title)

        # 上半部分：输入区
        splitter = QSplitter(Qt.Vertical)

        # 输入面板
        input_frame = QFrame()
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(12)

        # 音频选择
        audio_row = QHBoxLayout()
        self.audio_label = QLabel("未选择音频")
        self.audio_label.setStyleSheet("color: #666; font-size: 13px;")
        audio_row.addWidget(self.audio_label, 1)

        select_audio = QPushButton("选择音频")
        select_audio.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        select_audio.clicked.connect(self._select_audio)
        audio_row.addWidget(select_audio)
        input_layout.addLayout(audio_row)

        # 文案输入
        script_header = QHBoxLayout()
        script_label = QLabel("文案 (每行一句，或粘贴整段自动断句)")
        script_label.setStyleSheet("color: #333; font-size: 13px; font-weight: bold;")
        script_header.addWidget(script_label)

        script_header.addStretch()

        # 自动断句按钮
        auto_split_btn = QPushButton("  自动断句")
        auto_split_btn.setStyleSheet("""
            QPushButton {
                background: #e8f0fe;
                color: #1a73e8;
                border: 1px solid #c6d9f5;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover { background: #d4e4fc; }
        """)
        auto_split_btn.setCursor(Qt.PointingHandCursor)
        auto_split_btn.clicked.connect(self._auto_split_script)
        script_header.addWidget(auto_split_btn)

        input_layout.addLayout(script_header)

        self.script_text = QTextEdit()
        self.script_text.setPlaceholderText(
            "输入文案，每行一句。\n"
            "例如：\n"
            "城市的夜晚灯火辉煌\n"
            "行人匆匆走过街头\n"
            "霓虹灯映照着每个人的脸\n\n"
            "提示：粘贴整段文字后，点击「自动断句」按钮自动分句"
        )
        self.script_text.setMaximumHeight(150)
        self.script_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
            }
            QTextEdit:focus { border-color: #1a73e8; }
        """)
        input_layout.addWidget(self.script_text)

        # 参数行
        params_row = QHBoxLayout()
        params_row.setSpacing(16)

        # 方向选择
        params_row.addWidget(QLabel("方向:"))
        self.orientation = QComboBox()
        self.orientation.addItems(["竖屏 9:16", "横屏 16:9"])
        self.orientation.setFixedWidth(120)
        params_row.addWidget(self.orientation)

        # 每段时长
        params_row.addWidget(QLabel("每段时长:"))
        self.seg_duration = QDoubleSpinBox()
        self.seg_duration.setRange(1.0, 15.0)
        self.seg_duration.setValue(4.0)
        self.seg_duration.setSuffix("s")
        self.seg_duration.setFixedWidth(80)
        params_row.addWidget(self.seg_duration)

        # top-k
        params_row.addWidget(QLabel("候选数:"))
        self.top_k = QSpinBox()
        self.top_k.setRange(1, 10)
        self.top_k.setValue(3)
        self.top_k.setFixedWidth(60)
        params_row.addWidget(self.top_k)

        params_row.addStretch()

        # 合成按钮
        self.compose_btn = QPushButton("  开始合成视频")
        self.compose_btn.setFont(QFont("Microsoft YaHei", 13, QFont.Bold))
        self.compose_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 32px;
                font-size: 13px;
            }
            QPushButton:hover { background: #1557b0; }
            QPushButton:disabled { background: #ccc; }
        """)
        self.compose_btn.clicked.connect(self._on_compose)
        params_row.addWidget(self.compose_btn)

        input_layout.addLayout(params_row)
        splitter.addWidget(input_frame)

        # 下半部分：匹配结果预览
        result_frame = QFrame()
        result_layout = QVBoxLayout(result_frame)
        result_layout.setContentsMargins(0, 0, 0, 0)

        result_header = QLabel("匹配结果预览")
        result_header.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        result_header.setStyleSheet("color: #333;")
        result_layout.addWidget(result_header)

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(["文案", "匹配素材", "相似度", "时长", "场景"])
        self.result_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.result_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.result_table.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                gridline-color: #f0f0f0;
                font-size: 12px;
            }
            QTableWidget::item { padding: 6px; }
            QTableWidget::item:selected { background: #e8f0fe; color: #333; }
            QHeaderView::section {
                background: #f8f9fa;
                border: none;
                border-bottom: 1px solid #e0e0e0;
                padding: 8px;
                font-weight: bold;
            }
        """)
        self.result_table.verticalHeader().setVisible(False)
        result_layout.addWidget(self.result_table, 1)

        # 导出选项
        export_row = QHBoxLayout()
        export_row.addStretch()

        self.export_xml_btn = QPushButton("导出 PR XML")
        self.export_xml_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        self.export_xml_btn.setEnabled(False)
        self.export_xml_btn.clicked.connect(self._export_premiere)
        export_row.addWidget(self.export_xml_btn)

        self.export_edl_btn = QPushButton("导出 DaVinci EDL")
        self.export_edl_btn.setStyleSheet("""
            QPushButton {
                background: #f1f3f4;
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
            }
            QPushButton:hover { background: #e8eaed; }
        """)
        self.export_edl_btn.setEnabled(False)
        self.export_edl_btn.clicked.connect(self._export_davinci)
        export_row.addWidget(self.export_edl_btn)

        result_layout.addLayout(export_row)
        splitter.addWidget(result_frame)

        splitter.setSizes([300, 300])
        layout.addWidget(splitter, 1)

    def set_script_text(self, text):
        self.script_text.setPlainText(text)

    def set_audio_path(self, path):
        self._audio_path = path
        self.audio_label.setText(f"已选择: {Path(path).name}")
        self.audio_label.setStyleSheet("color: #333; font-size: 13px; font-weight: bold;")

    def _select_audio(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择音频文件", "",
            "音频文件 (*.mp3 *.wav *.m4a *.aac *.ogg);;所有文件 (*)"
        )
        if path:
            self.set_audio_path(path)

    def _auto_split_script(self):
        """自动断句功能"""
        text = self.script_text.toPlainText().strip()
        if not text:
            return

        # 断句规则：
        # 1. 每行≤8字 — 硬性上限（纯文字，不含标点）
        # 2. 去掉标点符号 — 标点可以自然断开
        # 3. 在"的"字处优先断句 — 如果句子太长且出现"的"，把"的"后面的话断开
        # 4. 保留段落标记 — "文案 01"等标记独立成行

        MAX_CHARS = 8  # 每行最大字数（不含标点）

        # 所有标点符号
        all_marks = set('，。！？、；：,.!?;:…—""''「」『』【】《》()（）')

        # 段落标记模式
        paragraph_pattern = re.compile(r'^(文案|段落|Part|Scene|场景)\s*\d+', re.IGNORECASE)

        def remove_marks(text):
            """去掉标点符号"""
            return ''.join(char for char in text if char not in all_marks)

        def split_sentence(sentence, max_len):
            """拆分一个句子，确保每行不超过最大字数"""
            sentence = sentence.strip()
            if not sentence:
                return []

            # 去掉标点符号
            clean_sentence = remove_marks(sentence)

            # 如果长度在限制内，直接返回
            if len(clean_sentence) <= max_len:
                return [clean_sentence]

            # 尝试在"的"字处断句
            result = []
            current = ""

            for i, char in enumerate(clean_sentence):
                # 如果当前行已满
                if len(current) >= max_len:
                    # 强制断句
                    result.append(current)
                    current = char
                else:
                    current += char

                    # 检查是否在"的"字处，且当前行长度合适
                    if char == '的' and len(current) >= max_len - 1:
                        result.append(current)
                        current = ""

            # 保存最后一部分
            if current:
                result.append(current)

            return result

        lines = text.split('\n')
        result_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检查是否是段落标记
            if paragraph_pattern.match(line):
                result_lines.append(line)
                continue

            # 去掉标点后检查长度
            clean_line = remove_marks(line)
            if len(clean_line) <= MAX_CHARS:
                result_lines.append(clean_line)
                continue

            # 处理长句子
            split_result = split_sentence(line, MAX_CHARS)
            result_lines.extend(split_result)

        # 更新文本框
        self.script_text.setPlainText('\n'.join(result_lines))

    def _split_text_to_lines(self, text):
        """将文本按行/句号分句（用于合成）"""
        lines = []
        for line in text.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            # 按句号分长句
            parts = re.split(r'[。！？!?]', line)
            for p in parts:
                p = p.strip()
                if p:
                    lines.append(p)
        return lines if lines else [text.strip()]

    def _on_compose(self):
        script = self.script_text.toPlainText().strip()
        if not script:
            QMessageBox.warning(self, "提示", "请输入文案")
            return

        # 音频检测
        if not self._audio_path:
            reply = QMessageBox.question(
                self, "音频检测",
                "您还没有选择音频文件。\n\n"
                "• 点击「是」继续无音频生成\n"
                "• 点击「否」返回选择音频",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                return

        lines = self._split_text_to_lines(script)
        orientation = "vertical" if self.orientation.currentIndex() == 0 else "horizontal"

        self.compose_btn.setEnabled(False)
        self.progress = ProgressDialog("搜索匹配素材...")
        self.progress.show()

        def do_search():
            ensure_smart_edit_path()
            from smart_edit.searcher import VideoSearcher

            config = load_config()
            if orientation == "vertical":
                config.output_resolution = (1080, 1920)
            else:
                config.output_resolution = (1920, 1080)

            searcher = VideoSearcher(config)
            matched = []
            used_files = set()

            for i, line in enumerate(lines):
                self.progress.update_progress(
                    int((i / len(lines)) * 80),
                    f"搜索第{i+1}/{len(lines)}句: {line[:30]}..."
                )
                results = searcher.search(line, top_k=self.top_k.value(),
                                          min_stability=config.stability_threshold)
                chosen = None
                for r in results:
                    if r.file_path not in used_files:
                        chosen = r
                        break
                if chosen is None and results:
                    chosen = results[0]
                if chosen:
                    matched.append((line, chosen))
                    used_files.add(chosen.file_path)

            return lines, matched, config

        self.worker = Worker(do_search)
        self.worker.finished.connect(self._on_search_done)
        self.worker.error.connect(self._on_search_error)
        self.worker.start()

    def _on_search_done(self, result):
        lines, matched, config = result
        self._matched_clips = matched
        self._config = config

        # 填充结果表格
        self.result_table.setRowCount(len(matched))
        for i, (line, clip) in enumerate(matched):
            self.result_table.setItem(i, 0, QTableWidgetItem(line[:50]))
            self.result_table.setItem(i, 1, QTableWidgetItem(Path(clip.file_path).name))
            self.result_table.setItem(i, 2, QTableWidgetItem(f"{clip.score:.2f}"))
            self.result_table.setItem(i, 3, QTableWidgetItem(f"{clip.duration:.1f}s"))
            self.result_table.setItem(i, 4, QTableWidgetItem(clip.scene_type))

        self.compose_btn.setEnabled(True)
        self.export_xml_btn.setEnabled(bool(matched))
        self.export_edl_btn.setEnabled(bool(matched))
        self.progress.set_finished(f"找到 {len(matched)}/{len(lines)} 个匹配素材")

        if matched:
            self._do_compose(lines, matched, config)

    def _on_search_error(self, msg):
        self.compose_btn.setEnabled(True)
        self.progress.set_finished("搜索失败")
        QMessageBox.critical(self, "搜索失败", msg)

    def _do_compose(self, lines, matched, config):
        """执行视频合成"""
        self.progress.update_progress(80, "开始合成视频...")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "保存视频", "output.mp4", "视频文件 (*.mp4)"
        )
        if not output_path:
            self.progress.set_finished("已取消")
            return

        def do_compose():
            ensure_smart_edit_path()
            from smart_edit.composer import VideoComposer

            clips = [c for _, c in matched]
            composer = VideoComposer(config)
            composer.compose(
                matched_clips=clips,
                script_lines=lines,
                audio_path=self._audio_path if self._audio_path else None,
                output_path=output_path,
                segment_duration=self.seg_duration.value(),
            )
            return output_path

        self.worker2 = Worker(do_compose)
        self.worker2.finished.connect(lambda p: self.progress.set_finished(f"视频已保存: {p}"))
        self.worker2.error.connect(lambda e: (self.progress.set_finished("合成失败"), QMessageBox.critical(self, "合成失败", e)))
        self.worker2.start()

    def _export_premiere(self):
        if not self._matched_clips:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出PR XML", "timeline.xml", "XML文件 (*.xml)")
        if not path:
            return
        try:
            ensure_smart_edit_path()
            from smart_edit.xml_exporter import generate_premiere_xml
            clips = [c for _, c in self._matched_clips]
            lines = [l for l, _ in self._matched_clips]
            generate_premiere_xml(clips, lines, path)
            QMessageBox.information(self, "导出成功", f"PR XML已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", str(e))

    def _export_davinci(self):
        if not self._matched_clips:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出DaVinci EDL", "timeline.edl", "EDL文件 (*.edl)")
        if not path:
            return
        try:
            ensure_smart_edit_path()
            from smart_edit.xml_exporter import generate_davinci_edl
            clips = [c for _, c in self._matched_clips]
            lines = [l for l, _ in self._matched_clips]
            generate_davinci_edl(clips, lines, path)
            QMessageBox.information(self, "导出成功", f"DaVinci EDL已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", str(e))
