"""配置助手：构建带正确模型路径的Config对象"""
import sys
from pathlib import Path

from .model_manager import get_whisper_model_path, get_text2vec_model_path

# smart-edit 可能的位置
SMART_EDIT_CANDIDATES = [
    Path(__file__).parent.parent.parent / "smart-edit",  # Auto-editing/smart-edit
    Path(__file__).parent.parent.parent.parent / "smart-edit",  # Claudecode use/smart-edit
    Path(__file__).parent.parent.parent.parent / ".claude" / "skills" / "smart-edit",
]


def get_smart_edit_path() -> str:
    for candidate in SMART_EDIT_CANDIDATES:
        if candidate.exists() and (candidate / "smart_edit").is_dir():
            return str(candidate.resolve())
    # 回退到第一个候选
    return str(SMART_EDIT_CANDIDATES[0].resolve())


def ensure_smart_edit_path():
    """确保smart-edit在sys.path中"""
    p = get_smart_edit_path()
    if p not in sys.path:
        sys.path.insert(0, p)


def load_config():
    """加载配置并注入正确的模型路径"""
    ensure_smart_edit_path()
    from smart_edit.config import Config

    config = Config.load()

    # 覆盖为模型管理器提供的路径
    config.embedding_model = get_text2vec_model_path()

    return config
