"""打包前：把本地已有模型复制到 models/ 目录"""
import shutil
from pathlib import Path

MODELS_DIR = Path(__file__).parent / "models"

# 本地已有模型路径
LOCAL_TEXT2VEC = Path("E:/Claudecode use/text2vec-base-chinese")
LOCAL_WHISPER_CACHE = Path.home() / ".cache" / "whisper"


def copy_text2vec():
    dst = MODELS_DIR / "text2vec-base-chinese"
    if dst.exists():
        print(f"text2vec 已存在，跳过: {dst}")
        return
    if not LOCAL_TEXT2VEC.exists():
        print(f"未找到本地text2vec模型: {LOCAL_TEXT2VEC}")
        return
    print(f"复制 text2vec: {LOCAL_TEXT2VEC} -> {dst}")
    shutil.copytree(LOCAL_TEXT2VEC, dst)


def copy_whisper(model_name="small"):
    dst = MODELS_DIR / "whisper"
    dst_file = dst / f"{model_name}.pt"
    if dst_file.exists():
        print(f"Whisper {model_name} 已存在，跳过: {dst_file}")
        return
    src = LOCAL_WHISPER_CACHE / f"{model_name}.pt"
    if not src.exists():
        print(f"未找到本地Whisper模型: {src}")
        return
    dst.mkdir(parents=True, exist_ok=True)
    print(f"复制 Whisper: {src} -> {dst_file}")
    shutil.copy2(src, dst_file)


if __name__ == "__main__":
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    copy_text2vec()
    copy_whisper("medium")
    print("\n完成！模型已复制到 models/ 目录，可以打包了。")
