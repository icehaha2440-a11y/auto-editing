"""素材库管理页面：索引、浏览、搜索素材"""
import json
import os
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit, QComboBox,
    QFileDialog, QMessageBox, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from ..utils.worker import Worker
from ..utils.config_helper import load_config, ensure_smart_edit_path
from ..widgets.progress_dialog import ProgressDialog


class AssetsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._load_assets()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # 标题行
        header = QHBoxLayout()
        title = QLabel("素材库管理")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setStyleSheet("color: #333;")
        header.addWidget(title)
        header.addStretch()

        self.index_btn = QPushButton("  索引素材库")
        self.index_btn.setFont(QFont("Microsoft YaHei", 12))
        self.index_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
            }
            QPushButton:hover { background: #1557b0; }
        """)
        self.index_btn.clicked.connect(self._on_index)
        header.addWidget(self.index_btn)

        self.fast_index_btn = QPushButton("  快速索引(并发)")
        self.fast_index_btn.setFont(QFont("Microsoft YaHei", 12))
        self.fast_index_btn.setStyleSheet("""
            QPushButton {
                background: #34a853;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-size: 13px;
            }
            QPushButton:hover { background: #2d8f47; }
        """)
        self.fast_index_btn.clicked.connect(self._on_fast_index)
        header.addWidget(self.fast_index_btn)

        layout.addLayout(header)

        # 搜索栏
        search_frame = QFrame()
        search_frame.setStyleSheet("""
            QFrame { background: white; border: 1px solid #e0e0e0; border-radius: 8px; padding: 8px; }
        """)
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(8, 4, 8, 4)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索素材描述...")
        self.search_input.setFixedHeight(36)
        self.search_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 13px;
                background: #fafafa;
            }
            QLineEdit:focus { border-color: #1a73e8; background: white; }
        """)
        self.search_input.returnPressed.connect(self._on_search)
        search_layout.addWidget(self.search_input, 1)

        self.scene_filter = QComboBox()
        self.scene_filter.setFixedHeight(36)
        self.scene_filter.setFixedWidth(120)
        self.scene_filter.addItem("全部场景")
        self.scene_filter.setStyleSheet("""
            QComboBox {
                border: 1px solid #ddd;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
                background: #fafafa;
            }
        """)
        search_layout.addWidget(self.scene_filter)

        search_btn = QPushButton("搜索")
        search_btn.setFixedHeight(36)
        search_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 20px;
                font-size: 13px;
            }
            QPushButton:hover { background: #1557b0; }
        """)
        search_btn.clicked.connect(self._on_search)
        search_layout.addWidget(search_btn)

        layout.addWidget(search_frame)

        # 素材表格
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["文件名", "场景", "描述", "时长", "稳定性", "分辨率", "路径"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setStyleSheet("""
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
                font-size: 12px;
            }
        """)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)

        # 底部状态栏
        self.status_label = QLabel("共 0 个素材")
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.status_label)

        self._all_assets = []

    def _load_assets(self):
        db_dir = Path.home() / ".smart-edit" / "chromadb"
        meta_file = db_dir / "assets.json"
        if not meta_file.exists():
            return
        try:
            self._all_assets = json.loads(meta_file.read_text(encoding="utf-8"))
            self._populate_table(self._all_assets)
            self._update_scene_filter()
        except Exception:
            pass

    def _populate_table(self, assets):
        self.table.setRowCount(len(assets))
        for i, a in enumerate(assets):
            name = Path(a.get("file_path", "")).name
            self.table.setItem(i, 0, QTableWidgetItem(name))
            self.table.setItem(i, 1, QTableWidgetItem(a.get("scene_type", "")))
            self.table.setItem(i, 2, QTableWidgetItem(a.get("description", "")[:80]))
            self.table.setItem(i, 3, QTableWidgetItem(f"{a.get('duration', 0):.1f}s"))
            self.table.setItem(i, 4, QTableWidgetItem(f"{a.get('stability_score', 0):.2f}"))
            w = a.get("width", 0)
            h = a.get("height", 0)
            self.table.setItem(i, 5, QTableWidgetItem(f"{w}x{h}" if w else ""))
            self.table.setItem(i, 6, QTableWidgetItem(a.get("file_path", "")))

        self.status_label.setText(f"共 {len(assets)} 个素材")

    def _update_scene_filter(self):
        scenes = sorted(set(a.get("scene_type", "") for a in self._all_assets if a.get("scene_type")))
        self.scene_filter.clear()
        self.scene_filter.addItem("全部场景")
        self.scene_filter.addItems(scenes)

    def _on_search(self):
        query = self.search_input.text().strip()
        scene = self.scene_filter.currentText()
        if scene == "全部场景":
            scene = None

        if not query and not scene:
            self._populate_table(self._all_assets)
            return

        # 语义搜索
        try:
            ensure_smart_edit_path()
            from smart_edit.searcher import VideoSearcher

            config = load_config()
            searcher = VideoSearcher(config)
            results = searcher.search(query or "通用", top_k=50, scene_type=scene)

            assets = []
            for r in results:
                assets.append({
                    "file_path": r.file_path,
                    "description": r.description,
                    "scene_type": r.scene_type,
                    "duration": r.duration,
                    "stability_score": r.stability_score,
                    "width": r.resolution[0],
                    "height": r.resolution[1],
                })
            self._populate_table(assets)
        except Exception as e:
            QMessageBox.warning(self, "搜索失败", str(e))

    def _on_index(self):
        folder = QFileDialog.getExistingDirectory(self, "选择素材库文件夹")
        if not folder:
            return

        self.index_btn.setEnabled(False)
        self.progress = ProgressDialog("索引素材库中...")
        self.progress.show()

        def do_index():
            ensure_smart_edit_path()
            from smart_edit.indexer import VideoIndexer

            config = load_config()
            indexer = VideoIndexer(config)
            indexer.index_folder(folder, force=False)
            return indexer.get_stats()

        self.worker = Worker(do_index)
        self.worker.finished.connect(self._on_index_done)
        self.worker.error.connect(self._on_index_error)
        self.worker.start()

    def _on_fast_index(self):
        folder = QFileDialog.getExistingDirectory(self, "选择素材库文件夹")
        if not folder:
            return

        self.fast_index_btn.setEnabled(False)
        self.progress = ProgressDialog("并发索引中(10路)...")
        self.progress.show()

        def do_fast_index():
            ensure_smart_edit_path()
            from smart_edit.concurrent_indexer import ConcurrentIndexer

            config = load_config()
            ci = ConcurrentIndexer(config, workers=10)
            ci.index_folder(folder, force=False)
            return {"status": "done"}

        self.worker = Worker(do_fast_index)
        self.worker.finished.connect(self._on_index_done)
        self.worker.error.connect(self._on_index_error)
        self.worker.start()

    def _on_index_done(self, result):
        self.index_btn.setEnabled(True)
        self.fast_index_btn.setEnabled(True)
        self.progress.set_finished("索引完成")
        self._load_assets()

    def _on_index_error(self, msg):
        self.index_btn.setEnabled(True)
        self.fast_index_btn.setEnabled(True)
        self.progress.set_finished("索引失败")
        self.progress.log.append(f"错误: {msg}")
        QMessageBox.critical(self, "索引失败", msg)
