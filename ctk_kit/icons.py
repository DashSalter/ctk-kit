# -*- coding: utf-8 -*-
"""内置图标：``ctk_kit/Icon`` 下的单色 PNG，运行时按颜色染色。

图标文件只画形状（白色 + alpha），颜色在加载时填，所以同一张图能适配不同
文字颜色和深浅外观。``icon()`` 返回 ``CTkImage``，里面同时带浅色/深色两张，
外观切换时 CustomTkinter 自己换图。

自定义图标先注册再按名字取::

    ctk.register_icon("brand", "D:/brand.png")
    label.configure(image=ctk.icon("brand", 18, color="#ff8800"))

``Icon/*.png`` 已写进 ``pyproject.toml`` 的 package-data，装 wheel 时会一起带上。
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import customtkinter as ctk

from . import tokens as T

try:  # Pillow 是硬依赖，但缺了也要能 import 库本身
    from PIL import Image

    _HAS_PIL = True
except Exception:  # noqa: BLE001
    _HAS_PIL = False

#: 内置图标目录。
ICON_DIR: Path = Path(__file__).resolve().parent / "Icon"

#: 用户注册的图标：名字 → 文件路径。
_CUSTOM: Dict[str, Path] = {}
#: 染色结果缓存：(路径, 尺寸, 浅色, 深色) → CTkImage。
_IMAGE_CACHE: Dict[tuple, ctk.CTkImage] = {}


def icon_path(name: str) -> Path:
    """按名字取图标文件路径；自定义注册的优先于内置。

    参数:
        name: 图标名（不含扩展名）。

    返回:
        对应的 ``.png`` 路径。

    异常:
        KeyError: 没有这个图标。
    """
    custom = _CUSTOM.get(str(name))
    if custom is not None:
        return custom
    path = ICON_DIR / f"{name}.png"
    if not path.is_file():
        raise KeyError(f"没有叫 {name!r} 的图标；可用：{', '.join(icon_names())}")
    return path


def register_icon(name: str, path: str | Path) -> Path:
    """注册一个自定义图标；之后 ``icon(name)`` 就能取到。

    参数:
        name: 图标名，和内置重名时覆盖内置。
        path: ``.png`` 文件路径。

    返回:
        规范化后的文件路径。

    异常:
        FileNotFoundError: 文件不存在。
    """
    file = Path(path).expanduser().resolve()
    if not file.is_file():
        raise FileNotFoundError(f"图标文件不存在：{file}")
    _CUSTOM[str(name)] = file
    return file


def unregister_icon(name: str) -> None:
    """移除自定义图标；如果和内置重名，内置图标会重新生效。"""
    _CUSTOM.pop(str(name), None)


def icon_names() -> list[str]:
    """当前可用的图标名（内置 + 自定义），按字母序。"""
    names = {path.stem for path in ICON_DIR.glob("*.png")}
    names.update(_CUSTOM)
    return sorted(names)


#: 染色图像的放大倍率。``CTkImage`` 会按控件缩放（125% / 150% 屏）把
#: ``size`` 再乘一次，所以这里必须交高分辨率图；刚好给 ``size`` 像素的话
#: 那一步就成了放大，箭头这类细线会立刻糊掉。
_RENDER_SCALE = 4


def _tint(path: Path, color: str, size: int) -> "Image.Image":
    """把单色 PNG 按 alpha 染成 ``color``，返回高分辨率版本。

    返回边长是 ``size * 4``（源图更小就按源图，不放大），最终由
    ``CTkImage`` 按屏幕缩放缩到物理像素，这样边缘是下采样出来的。
    """
    source = Image.open(path).convert("RGBA")
    target = max(1, int(size)) * _RENDER_SCALE
    # 源图本来就小就别放大；比 4 倍大就缩下来，省内存
    target = min(target, max(source.width, source.height))
    if source.size != (target, target):
        source = source.resize((target, target), Image.LANCZOS)
    layer = Image.new("RGBA", source.size, color)
    layer.putalpha(source.getchannel("A"))
    return layer


def icon(
    name: str,
    size: int = 16,
    *,
    color: Optional[str] = None,
    dark_color: Optional[str] = None,
) -> ctk.CTkImage:
    """按名字取图标，返回可直接给控件用的 ``CTkImage``。

    参数:
        name: 图标名，见 :func:`icon_names`。
        size: 逻辑像素边长，默认 16。
        color: 浅色外观下的颜色，默认 ``COLOR_MUTED``。
        dark_color: 深色外观下的颜色，默认 ``COLOR_TEXT_SOFT``。

    返回:
        ``CTkImage``；相同（名字、尺寸、颜色）会复用同一个对象。
    """
    if not _HAS_PIL:
        raise RuntimeError("图标染色需要 Pillow：pip install pillow")
    light = str(color or T.COLOR_MUTED)
    dark = str(dark_color or T.COLOR_TEXT_SOFT)
    path = icon_path(name)
    key = (str(path), int(size), light, dark)
    cached = _IMAGE_CACHE.get(key)
    if cached is not None:
        return cached
    image = ctk.CTkImage(
        light_image=_tint(path, light, int(size)),
        dark_image=_tint(path, dark, int(size)),
        size=(int(size), int(size)),
    )
    _IMAGE_CACHE[key] = image
    return image
