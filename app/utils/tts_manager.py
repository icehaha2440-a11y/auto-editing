"""TTS 管理器：集成 MiMo V2.5 TTS 语音合成"""
import os
import sys
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Callable

from .model_manager import get_tts_scripts_dir


# MiMo TTS API Key (从设置页面配置)
MIMO_API_KEY = ""  # 请在设置页面配置 API Key

# TTS 脚本路径
TTS_SCRIPTS_DIR = get_tts_scripts_dir()

# 预置音色列表
PRESET_VOICES = [
    {"name": "冰糖", "id": "冰糖", "lang": "中文", "gender": "女性", "style": "活泼少女"},
    {"name": "茉莉", "id": "茉莉", "lang": "中文", "gender": "女性", "style": "知性女声"},
    {"name": "苏打", "id": "苏打", "lang": "中文", "gender": "男性", "style": "阳光少年"},
    {"name": "白桦", "id": "白桦", "lang": "中文", "gender": "男性", "style": "成熟男声"},
    {"name": "Mia", "id": "Mia", "lang": "English", "gender": "Female", "style": "Lively girl"},
    {"name": "Chloe", "id": "Chloe", "lang": "English", "gender": "Female", "style": "Sweet Dreamy"},
    {"name": "Milo", "id": "Milo", "lang": "English", "gender": "Male", "style": "Sunny boy"},
    {"name": "Dean", "id": "Dean", "lang": "English", "gender": "Male", "style": "Steady Gentle"},
]

# 风格标签
STYLE_TAGS = {
    "基础情绪": ["开心", "悲伤", "愤怒", "恐惧", "惊讶", "兴奋", "委屈", "平静", "冷漠"],
    "复合情绪": ["怅然", "欣慰", "无奈", "愧疚", "释然", "嫉妒", "厌倦", "忐忑", "动情"],
    "整体语调": ["温柔", "高冷", "活泼", "严肃", "慵懒", "俏皮", "深沉", "干练", "凌厉"],
    "音色定位": ["磁性", "醇厚", "清亮", "空灵", "稚嫩", "苍老", "甜美", "沙哑", "醇雅"],
    "人设腔调": ["夹子音", "御姐音", "正太音", "大叔音", "台湾腔"],
    "方言": ["东北话", "四川话", "河南话", "粤语"],
}


def get_tts_manager():
    """获取 TTS 管理器实例"""
    return TTSManager()


class TTSManager:
    """TTS 管理器"""

    def __init__(self):
        self.api_key = self._load_api_key()
        self.scripts_dir = TTS_SCRIPTS_DIR
        self._setup_env()

    def _load_api_key(self) -> str:
        """从配置文件加载 API Key"""
        config_path = Path(__file__).parent.parent.parent / "config.json"
        if not config_path.exists():
            config_path = Path.home() / ".smart-edit" / "config.json"

        if config_path.exists():
            try:
                with open(config_path, encoding="utf-8") as f:
                    cfg = json.load(f)
                tts_cfg = cfg.get("tts", {})
                api_key = tts_cfg.get("api_key", "")
                if api_key:
                    return api_key
            except Exception:
                pass

        # 备选：使用内置 Key
        return MIMO_API_KEY

    def _setup_env(self):
        """设置环境变量"""
        os.environ["MIMO_API_KEY"] = self.api_key

    def get_preset_voices(self) -> list:
        """获取预置音色列表"""
        return PRESET_VOICES

    def get_style_tags(self) -> dict:
        """获取风格标签"""
        return STYLE_TAGS

    def synthesize(
        self,
        text: str,
        voice: str = "冰糖",
        context: Optional[str] = None,
        output_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        """
        预置音色语音合成

        Args:
            text: 要合成的文本
            voice: 音色名称
            context: 自然语言风格控制
            output_path: 输出路径
            progress_callback: 进度回调

        Returns:
            输出音频文件路径
        """
        if not output_path:
            output_path = tempfile.mktemp(suffix=".wav", dir=tempfile.gettempdir())

        script = self.scripts_dir / "mimo_tts.py"
        cmd = [
            sys.executable, str(script),
            "--text", text,
            "--voice", voice,
            "--output", output_path,
        ]

        if context:
            cmd.extend(["--context", context])

        return self._run_cmd(cmd, output_path, progress_callback)

    def synthesize_voiceclone(
        self,
        text: str,
        voice_file: str,
        context: Optional[str] = None,
        output_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        """
        音色克隆语音合成

        Args:
            text: 要合成的文本
            voice_file: 音色样本文件路径
            context: 自然语言风格控制/导演模式
            output_path: 输出路径
            progress_callback: 进度回调

        Returns:
            输出音频文件路径
        """
        if not output_path:
            output_path = tempfile.mktemp(suffix=".wav", dir=tempfile.gettempdir())

        script = self.scripts_dir / "mimo_tts_voiceclone.py"
        cmd = [
            sys.executable, str(script),
            "--text", text,
            "--voice-file", voice_file,
            "--output", output_path,
        ]

        if context:
            cmd.extend(["--context", context])

        return self._run_cmd(cmd, output_path, progress_callback)

    def synthesize_voicedesign(
        self,
        text: str,
        context: str,
        output_path: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        """
        音色设计语音合成

        Args:
            text: 要合成的文本
            context: 音色描述
            output_path: 输出路径
            progress_callback: 进度回调

        Returns:
            输出音频文件路径
        """
        if not output_path:
            output_path = tempfile.mktemp(suffix=".wav", dir=tempfile.gettempdir())

        script = self.scripts_dir / "mimo_tts_voicedesign.py"
        cmd = [
            sys.executable, str(script),
            "--text", text,
            "--context", context,
            "--output", output_path,
        ]

        return self._run_cmd(cmd, output_path, progress_callback)

    def _run_cmd(
        self,
        cmd: list,
        output_path: str,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        """执行命令"""
        try:
            if progress_callback:
                progress_callback("正在合成语音...")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            if result.returncode != 0:
                raise Exception(f"TTS 合成失败: {result.stderr}")

            if not Path(output_path).exists():
                raise Exception(f"输出文件不存在: {output_path}")

            if progress_callback:
                progress_callback("合成完成")

            return output_path

        except Exception as e:
            raise Exception(f"TTS 错误: {str(e)}")

    def speed_up_audio(
        self,
        input_path: str,
        output_path: str,
        speed: float = 1.5,
        preserve_pitch: bool = True,
    ) -> str:
        """
        变速音频

        Args:
            input_path: 输入音频路径
            output_path: 输出音频路径
            speed: 变速倍数 (1.0 = 原速, 1.5 = 1.5倍速, 2.0 = 2倍速)
            preserve_pitch: 是否保持音调不变 (True 使用 atempo, False 使用 asetrate)

        Returns:
            输出音频路径
        """
        if preserve_pitch:
            # atempo 滤镜：变速不变调
            # atempo 范围是 0.5~100.0，超出范围需要链式调用
            filters = []
            remaining = speed
            while remaining > 2.0:
                filters.append("atempo=2.0")
                remaining /= 2.0
            while remaining < 0.5:
                filters.append("atempo=0.5")
                remaining /= 0.5
            filters.append(f"atempo={remaining}")
            filter_str = ",".join(filters)
        else:
            # asetrate 滤镜：变速变调（改变采样率实现）
            # 先获取原始采样率
            probe_cmd = [
                "ffprobe", "-v", "quiet",
                "-select_streams", "a:0",
                "-show_entries", "stream=sample_rate",
                "-of", "csv=p=0",
                input_path,
            ]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            if probe_result.returncode == 0 and probe_result.stdout.strip():
                original_rate = int(probe_result.stdout.strip())
                new_rate = int(original_rate * speed)
                filter_str = f"asetrate={new_rate},aresample={original_rate}"
            else:
                # 回退到 atempo
                filter_str = f"atempo={speed}"

        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-filter:a", filter_str,
            output_path,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"音频变速失败: {result.stderr}")

        return output_path

    def trim_audio(
        self,
        input_path: str,
        output_path: str,
        start_time: float = 0,
        end_time: Optional[float] = None,
    ) -> str:
        """
        裁剪音频

        Args:
            input_path: 输入音频路径
            output_path: 输出音频路径
            start_time: 开始时间（秒）
            end_time: 结束时间（秒）

        Returns:
            输出音频路径
        """
        cmd = ["ffmpeg", "-y", "-i", input_path]

        if start_time > 0:
            cmd.extend(["-ss", str(start_time)])

        if end_time:
            cmd.extend(["-to", str(end_time)])

        cmd.append(output_path)

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"音频裁剪失败: {result.stderr}")

        return output_path
