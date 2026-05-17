"""模型管理器：定位模型文件路径"""
import sys
from pathlib import Path


def get_app_dir() -> Path:
    """获取应用根目录（打包后或开发时）"""
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS)
    return Path(__file__).parent.parent.parent


def get_models_dir() -> Path:
    return get_app_dir() / "models"


def get_whisper_model_path(model_name: str = "medium") -> str:
    """定位Whisper模型：打包目录 > 用户缓存 > 返回名称让whisper加载"""
    bundled = get_models_dir() / "whisper" / f"{model_name}.pt"
    if bundled.exists():
        return str(bundled)

    cached = Path.home() / ".cache" / "whisper" / f"{model_name}.pt"
    if cached.exists():
        return str(cached)

    return model_name


def get_text2vec_model_path() -> str:
    """定位text2vec模型：打包目录 > 本地默认路径"""
    bundled = get_models_dir() / "text2vec-base-chinese"
    if bundled.exists() and any(bundled.iterdir()):
        return str(bundled)

    local = Path("E:/Claudecode use/text2vec-base-chinese")
    if local.exists() and any(local.iterdir()):
        return str(local)

    return str(bundled)


def get_tts_scripts_dir() -> Path:
    """获取 TTS 脚本目录"""
    return get_app_dir() / "mimo_tts" / "scripts"


def get_model_status() -> dict:
    """检查模型是否就绪"""
    whisper_path = get_whisper_model_path("medium")
    text2vec_path = get_text2vec_model_path()
    tts_scripts_dir = get_tts_scripts_dir()

    return {
        "whisper_medium": Path(whisper_path).exists() and whisper_path.endswith(".pt"),
        "text2vec_base_chinese": Path(text2vec_path).exists() and any(Path(text2vec_path).iterdir()),
        "tts_scripts": tts_scripts_dir.exists() and any(tts_scripts_dir.glob("*.py")),
    }
