"""图片缓存：按「绝对路径 + 修改时间」缓存解码后的 RGBA 图片。

同一路径重复设置时复用实例，文件改动后修改时间变化会自然失效。
"""

from __future__ import annotations

import os
from typing import Dict, Tuple

try:
    from PIL import Image
except ImportError:  # Pillow 是 image 可选依赖，用到时再报错
    Image = None  # type: ignore[assignment]

_CACHE: Dict[Tuple[str, float], "Image.Image"] = {}


def open_image(path) -> "Image.Image":
    """读取图片文件，返回按路径与修改时间缓存的 RGBA 图片。

    参数:
        path: 图片路径，``str`` 或 ``pathlib.Path``。

    返回:
        ``PIL.Image.Image``；同一文件返回同一实例，不要原地修改（需改先 ``copy()``）。
    """
    if Image is None:
        raise ImportError(
            '图片缓存需要 Pillow，先执行 pip install "ctk-kit[image]"'
        )
    absolute = os.path.abspath(os.fspath(path))
    mtime = os.path.getmtime(absolute)
    key = (absolute, mtime)
    image = _CACHE.get(key)
    if image is None:
        with Image.open(absolute) as opened:
            # 调色板 / 灰度 / CMYK 统一转成 RGBA，透明背景交给调用方底色
            image = (
                opened.copy()
                if opened.mode in ("RGB", "RGBA")
                else opened.convert("RGBA")
            )
        _CACHE[key] = image
    return image


def clear() -> None:
    """清空缓存（文件被外部改写、或测试结束要释放内存时调用）。"""
    _CACHE.clear()
