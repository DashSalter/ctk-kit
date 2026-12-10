"""设计令牌：颜色、字体、圆角与间距。

令牌都是单个 ``#RRGGBB``，只有一套「毛玻璃」配色；模块纯常量、无运行时依赖。
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple, Union

# 令牌均为单个 ``#RRGGBB``；``ColorPair`` 二元组仅为兼容调用方配色。
ColorToken = str
ColorPair = Union[str, Tuple[str, str]]

# 字体规格：``(族, 字号)`` 或 ``(族, 字号, "bold")``，可直接传给 tk 控件。
FontSpec = Union[Tuple[str, int], Tuple[str, int, str]]

# ---- 字体 ----
# 微软雅黑在 Windows 上最稳；换平台时只改这一行。
FONT_NAME = "微软雅黑"

#: 字号缩放倍数，由 :func:`set_font_scale` 修改。
_FONT_SCALE: float = 1.0
#: 字号令牌的基准值 ``(字号, 字重)``，缩放以它为基数。
_FONT_BASE: Dict[str, Tuple[int, Optional[str]]] = {}

FONT_TITLE: FontSpec = (FONT_NAME, 20, "bold")  # 页面标题
FONT_CARD_TITLE: FontSpec = (FONT_NAME, 15, "bold")  # 卡片标题
FONT_SECTION: FontSpec = (FONT_NAME, 14, "bold")  # 设置页分区标题
FONT_BODY: FontSpec = (FONT_NAME, 13)  # 正文、输入框
FONT_TABLE: FontSpec = (FONT_NAME, 13)  # 表格正文与表头
FONT_TABLE_HEAD: FontSpec = (FONT_NAME, 13, "bold")  # 表格表头
FONT_SMALL: FontSpec = (FONT_NAME, 12)  # 次要说明、按钮
FONT_TINY: FontSpec = (FONT_NAME, 11)  # 时间戳、徽标旁边的信息
FONT_MICRO: FontSpec = (FONT_NAME, 13)  # 微型按钮、工具条
FONT_MICRO2: FontSpec = (FONT_NAME, 11)  # 微型按钮、工具条
FONT_BADGE: FontSpec = (FONT_NAME, 9)  # 分类徽标

_FONT_BASE.update(
    {
        "FONT_TITLE": (20, "bold"),
        "FONT_CARD_TITLE": (15, "bold"),
        "FONT_SECTION": (14, "bold"),
        "FONT_BODY": (13, None),
        "FONT_TABLE": (13, None),
        "FONT_TABLE_HEAD": (13, "bold"),
        "FONT_SMALL": (12, None),
        "FONT_TINY": (11, None),
        "FONT_MICRO": (13, None),
        "FONT_MICRO2": (11, None),
        "FONT_BADGE": (9, None),
    }
)


def _font_spec(size: int, weight: Optional[str]) -> FontSpec:
    """按族 + 字号 + 字重拼一个字体规格。"""
    spec = (FONT_NAME, max(1, int(size)))
    return spec if weight is None else (spec[0], spec[1], weight)


def set_font_family(family: str, *, scale: Optional[float] = None) -> List[str]:
    """临时更换全局字体族，并按当前缩放重算全部 ``FONT_*`` 令牌。

    只改模块常量；已建控件需自行 ``configure(font=...)``，通常由
    :func:`ctk_kit.fonts.apply_fonts` 统一处理。

    参数:
        family: 系统已安装的字体族名，如 ``"等线"`` / ``"Consolas"``。
        scale: 字号缩放倍数，``1.0`` 不缩放；不传则沿用当前值。

    返回:
        实际改动的令牌名列表；未变化时为空列表。
    """
    global FONT_NAME, _FONT_SCALE
    name = str(family).strip()
    if not name:
        raise ValueError("字体族不能为空")
    if scale is not None:
        _FONT_SCALE = max(0.5, min(2.0, float(scale)))
    changed: List[str] = []
    if FONT_NAME != name:
        FONT_NAME = name
        changed.append("FONT_NAME")
    module = globals()
    for token, (size, weight) in _FONT_BASE.items():
        target = _font_spec(round(size * _FONT_SCALE), weight)
        if module.get(token) != target:
            module[token] = target
            changed.append(token)
    return changed


def set_font_scale(scale: float) -> List[str]:
    """只缩放字号（字号令牌全部乘 ``scale``），字体族不变。

    参数:
        scale: ``1.0`` 是默认字号；``0.5``~``2.0`` 之间取值，超出会被夹住。

    返回:
        实际改动的令牌名列表。
    """
    return set_font_family(FONT_NAME, scale=scale)


def font_scale() -> float:
    """当前字号缩放倍数。"""
    return _FONT_SCALE

# ---- 颜色 ----
# 取值都是毛玻璃底上实际显示的那一个，改这一组即改整套外观。
COLOR_BG: ColorToken = "#0e0f12"  # 窗口底色
COLOR_SIDE: ColorToken = "#131418"  # 侧边栏 / 状态栏
# 标题栏：比内容区和侧边栏亮一档，突出顶栏层级
COLOR_TITLEBAR: ColorToken = "#1c1e25"
COLOR_CARD: ColorToken = "#181920"  # 卡片
# 输入类控件（输入框、下拉框、文本区）底色；描边仅 1px，靠它和卡片拉开层次。
COLOR_INPUT: ColorToken = "#22242c"
COLOR_BORDER: ColorToken = "#262831"  # 细边框：卡片、分割线
COLOR_BORDER_STRONG: ColorToken = "#3b3e4a"  # 轨道、未选中描边
# 输入类控件的 1px 描边：比 COLOR_BORDER 深一档，卡片上才看得出边界。
COLOR_BORDER_INPUT: ColorToken = "#343a47"
# 输入框悬停描边：比常态提亮一档，与聚焦主色区分。
COLOR_BORDER_INPUT_HOVER: ColorToken = "#3d4452"
# 勾选/单选框悬停描边：比 ``COLOR_BORDER_STRONG`` 略亮，不抢眼。
COLOR_BORDER_SUBTLE_HOVER: ColorToken = "#454b5a"

COLOR_TEXT: ColorToken = "#f1f3f6"
# 比 ``COLOR_TEXT`` 柔和一档：表格正文、密集列表用
COLOR_TEXT_SOFT: ColorToken = "#B1B6BD"
COLOR_MUTED: ColorToken = "#98a0ab"
COLOR_FAINT: ColorToken = "#6b7280"

COLOR_ACCENT: ColorToken = "#4c4b98"  # 主色：主按钮、链接
COLOR_ACCENT_HOVER: ColorToken = "#4B4D6B"
COLOR_ACCENT_TEXT: ColorToken = "#ffffff"

# 控件激活态专用色：勾选、单选、开关、滑块已填充、进度条、分段选中段。
# 透明底上青色发灰，用更沉的蓝才压得住。
COLOR_ACTIVE: ColorToken = "#606269"
COLOR_ACTIVE_HOVER: ColorToken = "#494A4F"
# 进度条前景色：从二级色复制，单独调不影响别处。
COLOR_PROGRESS: ColorToken = "#606269"
# 进度条背景色：轨道与滑块未填充段。
COLOR_PROGRESS_TRACK: ColorToken = "#3b3e4a"
# 进度条满值前景色：100% 时填充，默认比 ``COLOR_PROGRESS`` 亮一档。
COLOR_PROGRESS_FULL: ColorToken = "#8f97ab"
# 滑动条前景色：Slider/RangeSlider 已滑过段与圆球，与进度条分开调。
COLOR_SLIDER: ColorToken = "#606269"
# 滑动条背景色：Slider/RangeSlider 的轨道。
COLOR_SLIDER_TRACK: ColorToken = "#3b3e4a"
# 滑动条辅助色：圆球中心小圆点，Slider/RangeSlider/SeekBar 共用。
COLOR_SLIDER_KNOB: ColorToken = "#a0d0c8"
# 滑动条辅助高亮：悬停/拖动时中心小圆点的颜色。
COLOR_SLIDER_KNOB_HOVER: ColorToken = "#eaffff"
# 开关圆球：与轨道拉开明度差，拨到右边才看得清。
COLOR_BUTTON_KNOB: ColorToken = "#47F6FF"
# 开关悬停时的圆球色。
COLOR_BUTTON_KNOB_HOVER: ColorToken = "#eaffff"
# 三级颜色：开关圆球、勾选框勾、单选框中心点共用。
COLOR_KNOB: ColorToken = "#80b8ae"
# 上述圆球的悬停高亮色。
COLOR_KNOB_HOVER: ColorToken = "#eaffff"

COLOR_SOFT: ColorToken = "#22242c"  # 次要按钮底色
COLOR_SOFT_HOVER: ColorToken = "#2c2f38"

#: 分段选择容器与未选中段底色（内部使用）。
COLOR_SEGMENT: ColorToken = "#22242c"
#: 分段选择按钮自身（选中块）的填充色。
COLOR_SEGMENT_BUTTON: ColorToken = "#606269"
#: 分段选择悬停段的高亮底色。
COLOR_SEGMENT_HOVER: ColorToken = "#2c2f38"
# 比 ``COLOR_SOFT_HOVER`` 更淡一档：输入框内图标按钮悬停用。
COLOR_HOVER_FAINT: ColorToken = "#262932"

# 危险配色
COLOR_DANGER: ColorToken = "#FF4949"  # 红色本体：文字 / 实心底
COLOR_DANGER_SOFT: ColorToken = "#2E1618"  # 淡红底
COLOR_DANGER_SOFT_HOVER: ColorToken = "#4a2327"  # 淡红底悬停

COLOR_ERROR: ColorToken = "#f87171"
COLOR_SUCCESS: ColorToken = "#4ade80"
COLOR_WARNING: ColorToken = "#fbbf24"

# 滚动条比边框更淡一档：常驻右侧，太显眼会抢内容。
COLOR_SCROLLBAR: ColorToken = "#3d4350"
COLOR_SCROLLBAR_HOVER: ColorToken = "#535a6b"

# ---- 玻璃外观 ----
# 毛玻璃下窗口底与侧边栏画纯黑：DWM 的 acrylic 把黑色当透明，整窗透出桌面模糊。
# 卡片、输入框仍为实色，浮在玻璃之上。
COLOR_BG_GLASS: ColorToken = "#000000"
COLOR_SIDE_GLASS: ColorToken = "#000000"

# 顶部提示条按级别取色：info / success / warn / error。
STATUS_COLORS: Dict[str, ColorToken] = {
    "info": COLOR_MUTED,
    "success": COLOR_SUCCESS,
    "warn": COLOR_WARNING,
    "error": COLOR_ERROR,
}

# ---- 尺寸 ----
SCROLLBAR_WIDTH: int = 12
# 滑块两侧留白：可见宽度 = ``SCROLLBAR_WIDTH - 2 * SCROLLBAR_SPACING``。
# 4 会把滑块压成 4px 的细线（圆角看不出来），2 又太宽；3 是 6px 的折中。
SCROLLBAR_SPACING: int = 4
# ``bind_focus_border()`` 用的描边宽度，留给调用方按需选用。
# 必须为 2：canvas 无抗锯齿，1px 在 150% 缩放下会成段丢像素，导致边框断开。
BORDER_FOCUS_WIDTH: int = 2
RADIUS_SMALL: int = 7
RADIUS_MEDIUM: int = 8
RADIUS_LARGE: int = 12
RADIUS_PILL: int = 999  # 提示条这类胶囊形

SPACE_XS: int = 4
SPACE_SM: int = 8
SPACE_MD: int = 12
SPACE_LG: int = 16
SPACE_XL: int = 24
