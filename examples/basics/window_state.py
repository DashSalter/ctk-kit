"""示例用的窗口状态存储：几何、外观、主题等写进 ``~/.ctk-kit/window.json``。

核心库不负责持久化；这个对象传给 ``App(state=...)``，读取失败时回退默认值。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    from conf_base import ConfigBase, Section
except ImportError as exc:  # pragma: no cover - 只在没装示例依赖时触发
    raise ImportError(
        "示例里的窗口记忆用 conf_base 演示，核心库并不依赖它。\n"
        "先安装：pip install conf_base\n"
        "或者把 state=None 传进 App，不启用记忆功能。"
    ) from exc

__all__ = ["WindowState", "WindowStateStore", "default_config_path"]

_DEFAULT_WIDTH = 880
_DEFAULT_HEIGHT = 560

#: 配置文件里的段名。保持小写，旧版本写下的文件仍能读到。
_SECTION = "window"


def default_config_path() -> str:
    """默认配置文件：``~/.ctk-kit/window.json``。"""
    return str(Path.home() / ".ctk-kit" / "window.json")


class WindowState(ConfigBase):
    """配置文件模型：窗口几何、外观、毛玻璃与配色。"""

    _path = default_config_path()

    window = Section(_SECTION)
    width = window.field(default=_DEFAULT_WIDTH, validator=lambda v: v > 0)
    height = window.field(default=_DEFAULT_HEIGHT, validator=lambda v: v > 0)
    x = window.field(default=-1)
    y = window.field(default=-1)

    appearance = Section("appearance")
    mode = appearance.field(default="system")   # light / dark / system
    color = appearance.field(default="")        # 颜色主题名或文件路径
    backdrop = appearance.field(default="none")  # none / acrylic（毛玻璃）

    frost = Section("frost")
    #: 底层颜色窗口：底色、透明度（0 全透 / 255 最实）、外扩尺寸。
    frost_color = frost.field(default="#000000")
    frost_alpha = frost.field(default=56, validator=lambda v: 0 <= int(v) <= 255)
    frost_spread = frost.field(default=0, validator=lambda v: 0 <= int(v) <= 40)

    palette = Section("palette")
    #: 自定义主题：``{"令牌名": "#RRGGBB"}``，存成一行 JSON。
    palette_json = palette.field(default="")


class WindowStateStore:
    """把 :class:`WindowState` 包成 ``App(state=...)`` 要的形状。"""

    def read_geometry(self) -> Optional[Tuple[int, int, int, int]]:
        """读取 ``(宽, 高, x, y)``；无有效记录或文件损坏时返回 ``None``。"""
        try:
            width = int(WindowState.width.value)
            height = int(WindowState.height.value)
            x = int(WindowState.x.value)
            y = int(WindowState.y.value)
        except Exception:  # noqa: BLE001 - 配置损坏不该阻止窗口启动
            return None
        if width <= 0 or height <= 0:
            return None
        return width, height, x, y

    def write_geometry(self, width: int, height: int, x: int, y: int) -> None:
        """把窗口几何写进配置文件（宽高逻辑像素，x/y 屏幕物理像素）。"""
        with WindowState.window.batch():
            WindowState.width.value = int(width)
            WindowState.height.value = int(height)
            WindowState.x.value = int(x)
            WindowState.y.value = int(y)

    def read_appearance(self) -> str:
        """读取上次选择的外观：``"light"`` / ``"dark"`` / ``"system"``。"""
        try:
            mode = str(WindowState.mode.value)
        except Exception:  # noqa: BLE001 - 配置损坏时回到系统外观
            return "system"
        return mode if mode in ("light", "dark", "system") else "system"

    def write_appearance(self, mode: str) -> None:
        """记住当前外观。"""
        WindowState.mode.value = mode

    def read_color_theme(self) -> str:
        """读取上次选择的颜色主题；空字符串表示用默认值。"""
        try:
            return str(WindowState.color.value or "")
        except Exception:  # noqa: BLE001
            return ""

    def write_color_theme(self, name: str) -> None:
        """记住当前颜色主题（内置主题名或主题文件路径）。"""
        WindowState.color.value = name or ""

    def read_backdrop(self) -> str:
        """读取上次选择的底色：``"none"``（不透明）或 ``"acrylic"``（毛玻璃）。"""
        try:
            mode = str(WindowState.backdrop.value or "").strip().lower()
        except Exception:  # noqa: BLE001 - 配置损坏时回到不透明
            return "none"
        return "acrylic" if mode in ("acrylic", "glass", "毛玻璃", "玻璃") else "none"

    def write_backdrop(self, mode: str) -> None:
        """记住当前底色模式。"""
        WindowState.backdrop.value = "acrylic" if str(mode).lower() in (
            "acrylic", "glass", "毛玻璃", "玻璃"
        ) else "none"

    def read_frost(self) -> Optional[dict]:
        """读取 ``{"color", "alpha", "spread"}``；无记录或损坏时返回 ``None``。"""
        try:
            color = str(WindowState.frost_color.value or "").strip()
            alpha = int(WindowState.frost_alpha.value)
            spread = int(WindowState.frost_spread.value)
        except Exception:  # noqa: BLE001 - 配置损坏时回到默认
            return None
        if not color.startswith("#") or len(color) != 7:
            return None
        return {
            "color": color,
            "alpha": max(0, min(255, alpha)),
            "spread": max(0, min(40, spread)),
        }

    def write_frost(self, color: str, alpha: int, spread: int) -> None:
        """记住底层颜色窗口的底色、透明度和外扩尺寸。"""
        with WindowState.frost.batch():
            WindowState.frost_color.value = color
            WindowState.frost_alpha.value = int(alpha)
            WindowState.frost_spread.value = int(spread)

    def read_palette(self) -> Dict[str, Any]:
        """读取自定义主题的令牌覆盖；无记录或损坏时返回空字典。

        旧版写下的 ``[浅色, 深色]`` 取最后一项，兼容读回。
        """
        try:
            raw = str(WindowState.palette_json.value or "").strip()
            data = json.loads(raw) if raw else {}
        except Exception:  # noqa: BLE001 - 配置损坏时回到默认配色
            return {}
        if not isinstance(data, dict):
            return {}

        palette: Dict[str, Any] = {}
        for name, value in data.items():
            if isinstance(value, str):
                palette[name] = value
            elif isinstance(value, (list, tuple)) and value:
                palette[name] = str(value[-1])
        return palette

    def write_palette(self, palette: Dict[str, Any]) -> None:
        """记住自定义主题的令牌覆盖；传空字典等于清空。"""
        data: Dict[str, Any] = {}
        for name, value in palette.items():
            if isinstance(value, (list, tuple)) and value:
                value = value[-1]
            if isinstance(value, str) and value:
                data[name] = value
        WindowState.palette_json.value = json.dumps(data, ensure_ascii=False)
