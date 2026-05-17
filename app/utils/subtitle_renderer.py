"""字幕渲染引擎：字幕样式、动画、导出"""
import re
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from PySide6.QtGui import (
    QPixmap, QPainter, QFont, QColor, QPen, QBrush,
    QFontMetrics, QLinearGradient
)
from PySide6.QtCore import Qt, QRect, QPoint


class AnimationType(Enum):
    """动画类型"""
    NONE = "无动画"
    CHAR_BY_CHAR = "逐字出现"
    FADE_IN = "淡入"
    KARAOKE = "卡拉OK高亮"
    TYPEWRITER = "打字机效果"
    POP = "弹出效果"
    SLIDE_UP = "从底部滑入"
    SLIDE_DOWN = "从顶部滑入"


@dataclass
class SubtitleStyle:
    """字幕样式"""
    font_family: str = "Microsoft YaHei"
    font_size: int = 24
    bold: bool = False
    italic: bool = False
    color: str = "#FFFFFF"
    shadow_color: str = "#000000"
    shadow_offset: int = 2
    outline_color: str = "#000000"
    outline_width: int = 1
    bg_color: str = "#00000080"
    position: str = "bottom"  # top, center, bottom (旧版兼容)
    pos_x: int = 50  # X 坐标百分比 (0-100)
    pos_y: int = 90  # Y 坐标百分比 (0-100)
    animation: str = "无动画"

    def to_dict(self) -> dict:
        return {
            'font_family': self.font_family,
            'font_size': self.font_size,
            'bold': self.bold,
            'italic': self.italic,
            'color': self.color,
            'shadow_color': self.shadow_color,
            'shadow_offset': self.shadow_offset,
            'outline_color': self.outline_color,
            'outline_width': self.outline_width,
            'bg_color': self.bg_color,
            'position': self.position,
            'pos_x': self.pos_x,
            'pos_y': self.pos_y,
            'animation': self.animation,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'SubtitleStyle':
        return cls(**data)


@dataclass
class SubtitleAnimation:
    """字幕动画配置"""
    animation_type: AnimationType = AnimationType.NONE
    duration: float = 0.5  # 动画时长（秒）
    delay: float = 0.0  # 延迟（秒）
    char_delay: float = 0.05  # 逐字动画的字间延迟（秒）

    def to_dict(self) -> dict:
        return {
            'animation_type': self.animation_type.value,
            'duration': self.duration,
            'delay': self.delay,
            'char_delay': self.char_delay,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'SubtitleAnimation':
        return cls(
            animation_type=AnimationType(data['animation_type']),
            duration=data.get('duration', 0.5),
            delay=data.get('delay', 0.0),
            char_delay=data.get('char_delay', 0.05),
        )


class SubtitleRenderer:
    """字幕渲染器"""

    def __init__(self):
        pass

    def render_preview(
        self,
        text: str,
        style: SubtitleStyle,
        width: int = 320,
        height: int = 180,
        progress: float = 1.0,  # 动画进度 0.0 - 1.0
    ) -> QPixmap:
        """
        渲染字幕预览

        Args:
            text: 字幕文本
            style: 字幕样式
            width: 画布宽度
            height: 画布高度
            progress: 动画进度 (0.0 - 1.0)

        Returns:
            预览图片
        """
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor("#333333"))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        # 根据预览窗口大小调整字体大小
        # 预览窗口较小，需要缩小字体以适应
        preview_font_size = max(12, min(style.font_size, width // 10, height // 8))

        # 创建字体
        font = QFont(style.font_family, preview_font_size)
        font.setBold(style.bold)
        font.setItalic(style.italic)

        # 计算文本区域
        metrics = QFontMetrics(font)
        text_rect = metrics.boundingRect(
            QRect(0, 0, width - 20, height - 20),
            Qt.AlignCenter | Qt.TextWordWrap,
            text
        )

        # 如果文本太大，进一步缩小字体
        while (text_rect.width() > width - 20 or text_rect.height() > height - 40) and preview_font_size > 8:
            preview_font_size -= 2
            font = QFont(style.font_family, preview_font_size)
            font.setBold(style.bold)
            font.setItalic(style.italic)
            metrics = QFontMetrics(font)
            text_rect = metrics.boundingRect(
                QRect(0, 0, width - 20, height - 20),
                Qt.AlignCenter | Qt.TextWordWrap,
                text
            )

        # 计算位置
        if style.position == "顶部":
            y = 10
        elif style.position == "居中":
            y = (height - text_rect.height()) // 2
        else:  # 底部
            y = height - text_rect.height() - 10

        text_rect.moveTop(y)
        text_rect.moveLeft((width - text_rect.width()) // 2)

        # 应用动画
        animation_type = AnimationType(style.animation)
        if animation_type != AnimationType.NONE:
            self._apply_animation(
                painter, text, font, text_rect, style, animation_type, progress
            )
        else:
            self._draw_text(painter, text, font, text_rect, style)

        painter.end()
        return pixmap

    def _draw_text(
        self,
        painter: QPainter,
        text: str,
        font: QFont,
        rect: QRect,
        style: SubtitleStyle,
        progress: float = 1.0,
    ):
        """绘制文本"""
        painter.setFont(font)

        # 绘制阴影
        if style.shadow_offset > 0:
            shadow_color = QColor(style.shadow_color)
            shadow_color.setAlpha(int(255 * progress))
            painter.setPen(shadow_color)
            shadow_rect = rect.translated(style.shadow_offset, style.shadow_offset)
            painter.drawText(shadow_rect, Qt.AlignCenter | Qt.TextWordWrap, text)

        # 绘制描边
        if style.outline_width > 0:
            outline_color = QColor(style.outline_color)
            outline_color.setAlpha(int(255 * progress))
            pen = QPen(outline_color, style.outline_width * 2)
            painter.setPen(pen)
            painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, text)

        # 绘制文字
        text_color = QColor(style.color)
        text_color.setAlpha(int(255 * progress))
        painter.setPen(text_color)
        painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, text)

    def _apply_animation(
        self,
        painter: QPainter,
        text: str,
        font: QFont,
        rect: QRect,
        style: SubtitleStyle,
        animation_type: AnimationType,
        progress: float,
    ):
        """应用动画效果"""
        if animation_type == AnimationType.FADE_IN:
            # 淡入效果
            self._draw_text(painter, text, font, rect, style, progress)

        elif animation_type == AnimationType.CHAR_BY_CHAR:
            # 逐字出现
            visible_chars = int(len(text) * progress)
            visible_text = text[:visible_chars]
            self._draw_text(painter, visible_text, font, rect, style)

        elif animation_type == AnimationType.TYPEWRITER:
            # 打字机效果
            visible_chars = int(len(text) * progress)
            visible_text = text[:visible_chars]
            # 添加光标
            if progress < 1.0:
                visible_text += "|"
            self._draw_text(painter, visible_text, font, rect, style)

        elif animation_type == AnimationType.POP:
            # 弹出效果
            if progress < 0.5:
                # 缩放动画
                scale = progress * 2
                painter.save()
                center = rect.center()
                painter.translate(center)
                painter.scale(scale, scale)
                painter.translate(-center)
                self._draw_text(painter, text, font, rect, style)
                painter.restore()
            else:
                self._draw_text(painter, text, font, rect, style)

        elif animation_type == AnimationType.SLIDE_UP:
            # 从底部滑入
            offset = int(rect.height() * (1 - progress))
            slide_rect = rect.translated(0, offset)
            self._draw_text(painter, text, font, slide_rect, style, progress)

        elif animation_type == AnimationType.SLIDE_DOWN:
            # 从顶部滑入
            offset = int(rect.height() * (1 - progress))
            slide_rect = rect.translated(0, -offset)
            self._draw_text(painter, text, font, slide_rect, style, progress)

        elif animation_type == AnimationType.KARAOKE:
            # 卡拉OK高亮
            self._draw_karaoke(painter, text, font, rect, style, progress)

        else:
            self._draw_text(painter, text, font, rect, style)

    def _draw_karaoke(
        self,
        painter: QPainter,
        text: str,
        font: QFont,
        rect: QRect,
        style: SubtitleStyle,
        progress: float,
    ):
        """绘制卡拉OK效果"""
        painter.setFont(font)
        metrics = QFontMetrics(font)

        # 计算每个字符的位置
        x = rect.x()
        y = rect.y()

        for i, char in enumerate(text):
            char_width = metrics.horizontalAdvance(char)
            char_rect = QRect(x, y, char_width, metrics.height())

            # 判断是否已高亮
            if i / len(text) <= progress:
                # 高亮状态
                highlight_color = QColor("#FFD700")  # 金色
                painter.setPen(highlight_color)
            else:
                # 未高亮状态
                normal_color = QColor(style.color)
                painter.setPen(normal_color)

            painter.drawText(char_rect, Qt.AlignCenter, char)
            x += char_width

    def parse_srt(self, srt_path: str) -> List[Dict]:
        """
        解析 SRT 文件

        Args:
            srt_path: SRT 文件路径

        Returns:
            字幕列表
        """
        subtitles = []

        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 解析 SRT 格式
        pattern = r'(\d+)\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\n([\s\S]*?)(?=\n\n|\Z)'
        matches = re.findall(pattern, content)

        for match in matches:
            index, start_time, end_time, text = match
            subtitles.append({
                'start': self._srt_time_to_seconds(start_time),
                'end': self._srt_time_to_seconds(end_time),
                'text': text.strip().replace('\n', ' '),
            })

        return subtitles

    def _srt_time_to_seconds(self, time_str: str) -> float:
        """SRT 时间格式转换为秒数"""
        hours, minutes, seconds = time_str.replace(',', '.').split(':')
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    def _seconds_to_srt_time(self, seconds: float) -> str:
        """秒数转换为 SRT 时间格式"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')

    def export_srt(self, subtitles: List[Dict], output_path: str):
        """
        导出 SRT 文件

        Args:
            subtitles: 字幕列表
            output_path: 输出路径
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, sub in enumerate(subtitles, 1):
                start_time = self._seconds_to_srt_time(sub['start'])
                end_time = self._seconds_to_srt_time(sub['end'])
                text = sub['text']

                f.write(f"{i}\n")
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{text}\n\n")

    def export_ass(
        self,
        subtitles: List[Dict],
        style: SubtitleStyle,
        output_path: str,
    ):
        """
        导出 ASS 文件

        Args:
            subtitles: 字幕列表
            style: 字幕样式
            output_path: 输出路径
        """
        # ASS 颜色格式: &HBBGGRR& (注意顺序是 BGR)
        def hex_to_ass_color(hex_color: str) -> str:
            hex_color = hex_color.lstrip('#')
            if len(hex_color) == 6:
                r, g, b = hex_color[:2], hex_color[2:4], hex_color[4:6]
                return f"&H00{b}{g}{r}&"
            elif len(hex_color) == 8:
                a, r, g, b = hex_color[:2], hex_color[2:4], hex_color[4:6], hex_color[6:8]
                return f"&H{a}{b}{g}{r}&"
            return "&H00FFFFFF&"

        # 使用坐标位置（pos_x, pos_y）
        # ASS 的 Alignment: 1-9（小键盘布局）
        # 为了支持精确坐标，使用 \pos(x,y) 标签
        # Alignment 设为 5（居中），然后用 \pos 控制位置
        alignment = 5

        # 计算像素位置（基于 1920x1080 分辨率）
        pos_x = int(1920 * style.pos_x / 100)
        pos_y = int(1080 * style.pos_y / 100)

        # 动画效果映射
        animation_effects = {
            "淡入": r"\fad(500,0)",
            "从底部滑入": rf"\move({pos_x},{pos_y + 100},{pos_x},{pos_y})",
            "从顶部滑入": rf"\move({pos_x},{pos_y - 100},{pos_x},{pos_y})",
            "弹出效果": r"\fscx0\fscy0\t(0,300,\fscx100\fscy100)",
        }
        effect = animation_effects.get(style.animation, "")

        # 构建 ASS 文件内容
        ass_content = f"""[Script Info]
Title: Auto-editing Subtitle
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style.font_family},{style.font_size},{hex_to_ass_color(style.color)},{hex_to_ass_color(style.color)},{hex_to_ass_color(style.outline_color)},{hex_to_ass_color(style.shadow_color)},{1 if style.bold else 0},{1 if style.italic else 0},0,0,100,100,0,0,1,{style.outline_width},{style.shadow_offset},{alignment},0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        # 添加字幕事件
        for sub in subtitles:
            start_time = self._seconds_to_ass_time(sub['start'])
            end_time = self._seconds_to_ass_time(sub['end'])
            text = sub['text']

            # 添加位置标签和效果标签
            pos_tag = rf"\pos({pos_x},{pos_y})"
            if effect:
                text = f"{{{pos_tag}{effect}}}{text}"
            else:
                text = f"{{{pos_tag}}}{text}"

            ass_content += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{text}\n"

        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(ass_content)

    def _seconds_to_ass_time(self, seconds: float) -> str:
        """秒数转换为 ASS 时间格式"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours}:{minutes:02d}:{secs:05.2f}"

    def generate_animation_frames(
        self,
        text: str,
        style: SubtitleStyle,
        animation_type: AnimationType,
        fps: int = 30,
        duration: float = 2.0,
        width: int = 1920,
        height: int = 1080,
    ) -> List[QPixmap]:
        """
        生成动画帧（用于 hyperframes 集成）

        Args:
            text: 字幕文本
            style: 字幕样式
            animation_type: 动画类型
            fps: 帧率
            duration: 动画时长（秒）
            width: 画布宽度
            height: 画布高度

        Returns:
            帧列表
        """
        frames = []
        total_frames = int(fps * duration)

        for frame_idx in range(total_frames):
            progress = frame_idx / total_frames
            pixmap = self.render_preview(text, style, width, height, progress)
            frames.append(pixmap)

        return frames

    def generate_hyperframes_html(
        self,
        text: str,
        style: SubtitleStyle,
        animation_type: AnimationType,
        duration: float = 2.0,
        width: int = 1920,
        height: int = 1080,
    ) -> str:
        """
        生成 hyperframes HTML（用于动画渲染）

        Args:
            text: 字幕文本
            style: 字幕样式
            animation_type: 动画类型
            duration: 动画时长（秒）
            width: 画布宽度
            height: 画布高度

        Returns:
            HTML 内容
        """
        # 动画 CSS
        animation_css = self._get_animation_css(animation_type, duration)

        # 位置样式
        position_styles = {
            "顶部": "top: 20px; left: 50%; transform: translateX(-50%);",
            "居中": "top: 50%; left: 50%; transform: translate(-50%, -50%);",
            "底部": "bottom: 20px; left: 50%; transform: translateX(-50%);",
        }
        position_style = position_styles.get(style.position, position_styles["底部"])

        # 字体样式
        font_weight = "bold" if style.bold else "normal"
        font_style = "italic" if style.italic else "normal"

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            margin: 0;
            padding: 0;
            width: {width}px;
            height: {height}px;
            background: transparent;
            overflow: hidden;
        }}

        .subtitle-container {{
            position: absolute;
            {position_style}
            text-align: center;
            max-width: 80%;
        }}

        .subtitle-text {{
            font-family: '{style.font_family}', sans-serif;
            font-size: {style.font_size}px;
            font-weight: {font_weight};
            font-style: {font_style};
            color: {style.color};
            text-shadow:
                {style.shadow_offset}px {style.shadow_offset}px {style.shadow_offset}px {style.shadow_color},
                -{style.outline_width}px -{style.outline_width}px 0 {style.outline_color},
                {style.outline_width}px -{style.outline_width}px 0 {style.outline_color},
                -{style.outline_width}px {style.outline_width}px 0 {style.outline_color},
                {style.outline_width}px {style.outline_width}px 0 {style.outline_color};
            line-height: 1.4;
            white-space: pre-wrap;
            {animation_css}
        }}
    </style>
</head>
<body>
    <div class="subtitle-container">
        <div class="subtitle-text">{text}</div>
    </div>
</body>
</html>"""

        return html

    def _get_animation_css(
        self,
        animation_type: AnimationType,
        duration: float,
    ) -> str:
        """获取动画 CSS"""
        if animation_type == AnimationType.FADE_IN:
            return f"""
                animation: fadeIn {duration}s ease-in;
                @keyframes fadeIn {{
                    from {{ opacity: 0; }}
                    to {{ opacity: 1; }}
                }}
            """
        elif animation_type == AnimationType.SLIDE_UP:
            return f"""
                animation: slideUp {duration}s ease-out;
                @keyframes slideUp {{
                    from {{
                        transform: translateY(100px);
                        opacity: 0;
                    }}
                    to {{
                        transform: translateY(0);
                        opacity: 1;
                    }}
                }}
            """
        elif animation_type == AnimationType.SLIDE_DOWN:
            return f"""
                animation: slideDown {duration}s ease-out;
                @keyframes slideDown {{
                    from {{
                        transform: translateY(-100px);
                        opacity: 0;
                    }}
                    to {{
                        transform: translateY(0);
                        opacity: 1;
                    }}
                }}
            """
        elif animation_type == AnimationType.POP:
            return f"""
                animation: pop {duration}s cubic-bezier(0.68, -0.55, 0.265, 1.55);
                @keyframes pop {{
                    0% {{
                        transform: scale(0);
                        opacity: 0;
                    }}
                    50% {{
                        transform: scale(1.2);
                    }}
                    100% {{
                        transform: scale(1);
                        opacity: 1;
                    }}
                }}
            """
        elif animation_type == AnimationType.TYPEWRITER:
            return f"""
                animation: typewriter {duration}s steps({len('text')}, end);
                @keyframes typewriter {{
                    from {{ width: 0; }}
                    to {{ width: 100%; }}
                }}
            """
        else:
            return ""
