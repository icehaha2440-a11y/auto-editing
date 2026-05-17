# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec 文件：打包即创AI剪辑工具箱桌面应用
# 用法: pyinstaller build.spec

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        # 打包模型文件
        ('models/whisper', 'models/whisper'),
        ('models/text2vec-base-chinese', 'models/text2vec-base-chinese'),
        # 打包 TTS 脚本
        ('mimo_tts/scripts', 'mimo_tts/scripts'),
    ],
    hiddenimports=[
        'smart_edit',
        'smart_edit.config',
        'smart_edit.indexer',
        'smart_edit.searcher',
        'smart_edit.composer',
        'smart_edit.transcriber',
        'smart_edit.xml_exporter',
        'smart_edit.usage_tracker',
        'smart_edit.concurrent_indexer',
        'smart_edit.analyzer',
        'smart_edit.stability',
        'whisper',
        'sentence_transformers',
        'torch',
        'numpy',
        'pydantic',
        'openai',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='即创AI剪辑工具箱',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='LOGO/favicon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='即创AI剪辑工具箱',
)
