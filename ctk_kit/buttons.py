"""按钮：主按钮、次要按钮、危险按钮，以及卡片里用的微型按钮。

所有工厂只返回未摆位的控件，不负责 ``pack`` / ``grid``；摆位交给调用方。
"""

from __future__ import annotations

import contextlib
import math
import tkinter as tk
import tkinter.font as tkfont
from functools import partial
from typing import Any, Callable, Dict, Optional

import customtkinter as ctk

from . import tokens as T
from .chain import Chainable
from .defaults import (
    BUTTON_BASE,
    BUTTON_DANGER,
    BUTTON_FLAT,
    BUTTON_OUTLINE,
    BUTTON_PRIMARY,
    BUTTON_SECONDARY,
    BUTTON_SOFT,
    _UNSET,
    _resolve_defaults,
    _resolve_group,
)
from .fonts import get_font
from .context_menu import ContextMenu
from .paint import blend_hex, cached
from .sugar import Bindable, Enablable, Textual
from .theme import ColorToken, color_of, parent_bg

# 无参回调；CTk 的 command 就是这么调的，不会传入事件对象。
Command = Optional[Callable[[], None]]

# 同一套字体反复测量很浪费，按字体规格缓存度量对象。
# 度量对象绑定在某个 Tk 解释器上，解释器销毁后需要清空（测试里有 fixture）。
_MEASURERS: Dict[tuple, tkfont.Font] = {}


def _measurer(font_spec: T.FontSpec) -> tkfont.Font:
    """返回 ``font_spec`` 对应的 ``tkfont.Font`` 度量对象，并按规格缓存。

    参数:
        font_spec: ``(字族, 字号)`` 或 ``(字族, 字号, "bold")``。

    返回:
        可用于 ``measure()`` / ``metrics()`` 的字体对象；相同规格返回同一实例。
    """
    key = tuple(font_spec)
    cached = _MEASURERS.get(key)
    if cached is None:
        cached = tkfont.Font(font=font_spec)
        _MEASURERS[key] = cached
    return cached


#: 旋转加载图的预渲染帧缓存：(图标名, 尺寸, 浅色, 深色) → CTkImage 元组。
_SPINNER_FRAMES: Dict[tuple, tuple] = {}

#: 转圈速度差：0 = 匀速；越大「起步/收尾慢、正对面快」越明显。
_SPIN_EASE = 0.6


def _spinner_delays(count: int, interval: int) -> tuple[int, ...]:
    """一圈内每帧的停留时间：起步慢、半圈（正对面）最快、收尾再慢下来。

    速度按 ``v(θ) = 1 - ease·cos(θ)`` 变化，θ 取每帧中点；一圈总时长
    保持 ``count * interval`` 不变，只重新分配每帧的时间。
    """
    speeds = [
        1.0 - _SPIN_EASE * math.cos(math.radians((index + 0.5) * 360.0 / count))
        for index in range(count)
    ]
    unit = interval * count / sum(1.0 / speed for speed in speeds)
    return tuple(max(1, int(round(unit / speed))) for speed in speeds)



def _spinner_frames(name: str, size: int, light: str, dark: str) -> tuple:
    """把单色加载图旋转成 12 张帧，返回 ``CTkImage`` 元组。

    在高分辨率画布上旋转、再用 LANCZOS 缩到目标尺寸，边缘是抗锯齿的；
    圆环中间保持透明，按钮底色透过来。相同参数只生成一次。
    """
    from PIL import Image

    from .icons import icon_path

    key = (str(name), int(size), light, dark)
    frames = _SPINNER_FRAMES.get(key)
    if frames:
        return frames

    source = Image.open(icon_path(name)).convert("RGBA")
    base = max(int(size) * 4, 64)
    source = source.resize((base, base), Image.LANCZOS)
    # 旋转后四角会扫到画布外：先把图摆进 2 倍大的透明画布正中
    canvas = Image.new("RGBA", (base * 2, base * 2), (0, 0, 0, 0))
    canvas.paste(source, (base // 2, base // 2))

    def tinted(frame, color):
        layer = Image.new("RGBA", frame.size, color)
        layer.putalpha(frame.getchannel("A"))
        return layer

    count = 12
    generated = []
    for index in range(count):
        rotated = canvas.rotate(-index * (360.0 / count), resample=Image.BICUBIC)
        frame = rotated.crop((base // 2, base // 2, base // 2 + base, base // 2 + base))
        generated.append(
            ctk.CTkImage(
                light_image=tinted(frame, light),
                dark_image=tinted(frame, dark),
                size=(int(size), int(size)),
            )
        )
    frames = tuple(generated)
    _SPINNER_FRAMES[key] = frames
    return frames


class _Spinner(ctk.CTkLabel):
    """按钮进入运行态时盖在中间的旋转圈。

    图片光栅化旋转后的帧轮播：中间透明，只挡住按钮中心，比 canvas 画弧平滑。
    每圈节奏是「起步慢 → 正对面最快 → 收尾慢」，比匀速更像在「转」。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        size: int = 18,
        color: Optional[str] = None,
        bg: str = "#000000",
        interval: int = 70,
    ) -> None:
        """``bg`` 必须和按钮底色一致，圆环外圈才看起来是按钮本身。"""
        light = str(color or T.COLOR_MUTED)
        dark = str(color or T.COLOR_TEXT_SOFT)
        frames = _spinner_frames("loading", size, light, dark)
        super().__init__(
            master,
            text="",
            image=frames[0],
            width=size,
            height=size,
            fg_color=bg,
            corner_radius=0,
        )
        self._frames = frames
        self._interval = int(interval)
        self._delays = _spinner_delays(len(frames), self._interval)
        self._index = 0
        self._job: Optional[str] = None

    def start(self) -> None:
        """开始转；已经在转就什么都不做。"""
        if self._job is None:
            self._tick()

    def stop(self) -> None:
        """停表；销毁前一定要调，否则 ``after`` 会打到已销毁的控件上。"""
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def destroy(self) -> None:
        """先停表再销毁。"""
        self.stop()
        super().destroy()

    def _tick(self) -> None:
        """换下一帧再按该帧的节奏约下一次；控件销毁了就安静退出。"""
        try:
            self._index = (self._index + 1) % len(self._frames)
            self.configure(image=self._frames[self._index])
            self._job = self.after(self._delays[self._index], self._tick)
        except tk.TclError:
            self._job = None


def _solid(color: Any) -> str:
    """把 CTk 选项里的颜色取成当前外观下的单值；``transparent`` 返回空串。"""
    if isinstance(color, (tuple, list)):
        values = [str(part) for part in color if part]
        if not values:
            return ""
        index = 0 if ctk.get_appearance_mode() == "Light" else len(values) - 1
        return values[min(index, len(values) - 1)]
    if isinstance(color, str) and color and color != "transparent":
        return color
    return ""


_TRANSPARENT_ICONS: Dict[tuple, ctk.CTkImage] = {}


def _transparent_icon(size: tuple) -> ctk.CTkImage:
    """同尺寸的全透明占位图：图标标签保留占位，内容却看不见。"""
    key = tuple(int(value) for value in size[:2])
    image = _TRANSPARENT_ICONS.get(key)
    if image is None:
        from PIL import Image

        blank = Image.new("RGBA", key, (0, 0, 0, 0))
        image = ctk.CTkImage(light_image=blank, dark_image=blank, size=key)
        _TRANSPARENT_ICONS[key] = image
    return image


class _ButtonBase(Enablable, Textual, Bindable):
    """两个按钮类共用的小方法：点一下、换回调、绑常用事件。"""

    def click(self) -> None:
        """以编程方式点一下，等价于 ``invoke()``。"""
        self.invoke()

    def set_width(self, width: int) -> "_ButtonBase":
        """改宽度（像素），返回自己，方便链式写。"""
        self.configure(width=int(width))
        return self

    def set_height(self, height: int) -> "_ButtonBase":
        """改高度（像素），返回自己，方便链式写。"""
        self.configure(height=int(height))
        return self

    def set_command(
        self, command: Command, *args: Any, **kwargs: Any
    ) -> "_ButtonBase":
        """换点击回调，返回自己；``command=None`` 表示不再响应点击。

        参数:
            command: 回调；``None`` 表示不再响应点击。多给的 ``*args`` / ``**kwargs``
                会先 partial 绑进去，因为 Tk 调回调时不传参。
        """
        if command is not None and (args or kwargs):
            command = partial(command, *args, **kwargs)
        # toggle 描边按钮的点击回调被 flip 包了一层，换回调要换到这里，
        # 否则会把 flip 覆盖掉、点一下只剩回调、高亮不再切换。
        if hasattr(self, "_outline_command"):
            self._outline_command = command
            return self
        self.configure(command=command)
        return self

    def set_icon(
        self,
        name: str = "",
        *,
        size: int = 15,
        side: str = "left",
    ) -> "_ButtonBase":
        """设置按钮图标，返回自己；``name=""`` 表示去掉图标。

        参数:
            name: 图标名，见 :func:`icons.icon_names`。
            size: 图标边长（像素），默认 15。
            side: 图标在文字的哪一侧，``"left"``（默认）或 ``"right"``。

        异常:
            ValueError: ``side`` 不是 ``left`` / ``right``。
        """
        if side not in ("left", "right"):
            raise ValueError('side 只能是 "left" 或 "right"')
        self._icon_name = name
        self._icon_size = int(size)
        self._icon_side = side
        if not name:
            self.configure(image=None, compound="center")
        else:
            from .icons import icon

            self.configure(image=icon(name, int(size)), compound=side)
        return self

    def set_icon_side(self, side: str) -> "_ButtonBase":
        """只改图标位置（``left`` / ``right``），图标本身不变。

        参数:
            side: 图标在文字的哪一侧。

        异常:
            ValueError: ``side`` 不是 ``left`` / ``right``。
        """
        if side not in ("left", "right"):
            raise ValueError('side 只能是 "left" 或 "right"')
        self._icon_side = side
        if getattr(self, "_icon_name", ""):
            self.configure(compound=side)
        return self

    #: 运行态转圈的边长上限（逻辑像素）。
    _SPIN_MAX = 20

    def set_loading(
        self, loading: bool = True, *, text: Optional[str] = None
    ) -> "_ButtonBase":
        """进入 / 退出「运行中」：藏起文字和图标，中间转个圈。

        进入时记住原来的文字、图标和回调，并把按钮置为点不动；退出时原样
        恢复。转圈是盖在按钮中心的图片帧，按钮尺寸不变。

        参数:
            loading: ``True`` 进入运行态，``False`` 退出。
            text: 退出运行态时的文字；``None`` 恢复进入前的文字。

        返回:
            按钮自己，方便链式写。
        """
        if loading:
            if getattr(self, "_loading", False):
                return self
            self._loading = True
            self._loading_text = self.cget("text")
            self._loading_image = self.cget("image")
            self._loading_command = self.cget("command")
            self._loading_hover = getattr(self, "_hover", True)
            # 运行中禁止悬停变色，先把按钮恢复常态底色，转圈方块才和它同色。
            self.configure(hover=False, command=None)
            self._on_leave()
            # 不删文字/图标，只把它们藏起来：标签一删 grid 就重排，按钮尺寸会变。
            self._hide_content()
            # 圈按按钮短边的一半取，随按钮大小缩放，不会顶到按钮边。
            height = int(self.cget("height") or 38)
            width = int(self.cget("width") or 0)
            short_side = min(height, width) if width else height
            size = max(10, min(self._SPIN_MAX, short_side // 2))
            self._spinner = _Spinner(
                self,
                size=size,
                # 圈跟文字同色；方块底色跟按钮一致，才看不出有方块。
                color=_solid(self.cget("text_color")) or T.COLOR_TEXT,
                bg=self._current_fill(),
            )
            self._spinner.place(relx=0.5, rely=0.5, anchor="center")
            self._spinner.start()
            return self

        if not getattr(self, "_loading", False):
            return self
        self._loading = False
        spinner = getattr(self, "_spinner", None)
        if spinner is not None:
            spinner.stop()
            spinner.destroy()
            self._spinner = None
        self.configure(
            text=getattr(self, "_loading_text", "") if text is None else text,
            image=getattr(self, "_loading_image", None),
            command=getattr(self, "_loading_command", None),
            hover=getattr(self, "_loading_hover", True),
        )
        # configure 走的是不重配色的重绘，文字 fg 还停在运行态涂的底色上，补回来。
        text_label = getattr(self, "_text_label", None)
        if text_label is not None:
            text_label.configure(
                fg=self._apply_appearance_mode(self.cget("text_color"))
            )
        return self

    def is_loading(self) -> bool:
        """当前是不是运行态。"""
        return bool(getattr(self, "_loading", False))

    def _current_fill(self) -> str:
        """按钮当前实际画出来的内填充色（透明底时取父级底色）。"""
        try:
            for item in self._canvas.find_withtag("inner_rectangle_1"):
                fill = self._canvas.itemcget(item, "fill")
                if fill:
                    return fill
        except tk.TclError:
            pass
        return _solid(self.cget("fg_color")) or parent_bg(self)

    def _hide_content(self) -> None:
        """把文字和图标藏起来，但保留两个标签，避免按钮因 grid 重排而变尺寸。"""
        fill = self._current_fill()
        text_label = getattr(self, "_text_label", None)
        if text_label is not None:
            # 文字涂成按钮底色：占位不变、看不见。
            text_label.configure(fg=fill)
        image_label = getattr(self, "_image_label", None)
        if image_label is not None:
            blank = _transparent_icon(self._loading_icon_dims())
            image_label.configure(
                image=blank.create_scaled_photo_image(
                    self._get_widget_scaling(), self._get_appearance_mode()
                )
            )

    def _loading_icon_dims(self) -> tuple:
        """当前图标的逻辑尺寸，用来生成同尺寸的透明占位图。"""
        image = getattr(self, "_image", None)
        if isinstance(image, ctk.CTkImage):
            size = getattr(image, "_size", None)
            if size:
                return tuple(size)
        if hasattr(image, "width"):
            return (image.width(), image.height())
        return (15, 15)


class CTkButton(Chainable, _ButtonBase, ctk.CTkButton):
    """带库默认样式的按钮：正文微软雅黑、38 高、9 圆角、浅灰底深色字。

    显式传参可覆盖任一默认值，例如传 ``fg_color=COLOR_ACCENT`` 就是主按钮样式。
    """

    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        """建一个带默认样式的按钮；显式参数会覆盖类说明里的默认值。"""
        _resolve_defaults(BUTTON_BASE, kwargs)
        font = kwargs.get("font")
        if font is not None and not isinstance(font, ctk.CTkFont):
            kwargs["font"] = get_font(font)
        super().__init__(master, **kwargs)


def _with_icon(
    button: "CTkButton",
    name: str,
    size: int,
    side: str,
) -> "CTkButton":
    """按需给按钮挂图标：``name`` 为空时原样返回，不改任何样式。"""
    if name:
        button.set_icon(name, size=size, side=side)
    return button


def PrimaryButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    radius: int = _UNSET,
    font: Any = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """强调色主按钮（保存 / 搜索 / 立即备份）。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_PRIMARY["width"]``，默认 120。
        height: 高度（像素）；不传用 ``defaults.BUTTON_PRIMARY["height"]``，默认 38。
        radius: 圆角半径；不传用 ``defaults.BUTTON_PRIMARY["corner_radius"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_PRIMARY["font"]``。
        icon: 可选图标名；传了就显示在文字旁边。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_PRIMARY,
        {"width": width, "height": height, "corner_radius": radius, "font": font},
    )
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color=T.COLOR_ACCENT,
            hover_color=T.COLOR_ACCENT_HOVER,
            text_color=T.COLOR_ACCENT_TEXT,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


def SecondaryButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    border_width: int = 0,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """浅底次要按钮。

    需要细边时直接传标准参数 ``border_width=1``，不再另设布尔开关。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_SECONDARY["width"]``，默认 76。
        height: 高度（像素）；不传用 ``defaults.BUTTON_SECONDARY["height"]``，默认 30。
        font: 字体规格；不传用 ``defaults.BUTTON_SECONDARY["font"]``。
        border_width: 边框宽度（像素），默认 0；传 1 就是一圈细边。
        icon: 可选图标名。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_SECONDARY,
        {"width": width, "height": height, "font": font},
    )
    h = style["height"]
    style["corner_radius"] = T.RADIUS_SMALL if h <= 30 else T.RADIUS_SMALL + 1
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            border_width=border_width,
            fg_color=T.COLOR_SOFT,
            hover_color=T.COLOR_SOFT_HOVER,
            text_color=T.COLOR_TEXT,
            # 底色是 COLOR_SOFT（#22242c），COLOR_BORDER（#262831）跟它只差几个
            # 色阶，画上去和没有边框一样；这里用亮一档的描边色。
            border_color=T.COLOR_BORDER_STRONG if border_width else T.COLOR_SOFT,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


def DangerButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """危险动作（删除 / 清空全部）：淡红底 + 红字，比纯红按钮安静。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_DANGER["width"]``。
        height: 高度（像素）；不传用 ``defaults.BUTTON_DANGER["height"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_DANGER["font"]``。
        icon: 可选图标名。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_DANGER,
        {"width": width, "height": height, "corner_radius": _UNSET, "font": font},
    )
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color=T.COLOR_DANGER_SOFT,
            hover_color=T.COLOR_DANGER_SOFT_HOVER,
            text_color=T.COLOR_DANGER,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


#: 描边按钮的三档色调：色调 -> (描边/文字色, 悬停底)。
_OUTLINE_TONES: Dict[str, tuple] = {
    "accent": (T.COLOR_ACCENT, T.COLOR_HOVER_FAINT),
    "neutral": (T.COLOR_BORDER_STRONG, T.COLOR_SOFT_HOVER),
    "danger": (T.COLOR_DANGER, T.COLOR_DANGER_SOFT),
}


def OutlineButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    tone: str = "accent",
    text_color: Optional[ColorToken] = None,
    toggle: bool = False,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    radius: int = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """描边按钮：空心底 + 1px 描边，文字默认用正文色。

    ``tone`` 换主色/中性/危险三套配色；``toggle=True`` 时点一下保持高亮，再点取消。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数；toggle 时在切换之后调用。
        tone: ``"accent"``（主色，默认）/ ``"neutral"``（灰色）/ ``"danger"``（红色）。
        text_color: 文字颜色，默认 ``tokens.COLOR_TEXT``（与普通按钮一致）。
        toggle: 是否开启「点击保持高亮」的开关行为，默认 ``False``。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_OUTLINE["width"]``。
        height: 高度（像素）；不传用 ``defaults.BUTTON_OUTLINE["height"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_OUTLINE["font"]``。
        radius: 圆角半径；不传用 ``defaults.BUTTON_OUTLINE["corner_radius"]``。

    返回:
        尚未摆位的 ``CTkButton``；``toggle=True`` 时另带
        ``toggled`` 属性与 ``get_toggled()`` / ``set_toggled()`` 方法。

    异常:
        ValueError: ``tone`` 不在 ``accent`` / ``neutral`` / ``danger`` 里。
    """
    if tone not in _OUTLINE_TONES:
        raise ValueError('tone 只能是 "accent"、"neutral" 或 "danger"')
    style = _resolve_group(
        BUTTON_OUTLINE,
        {
            "width": width,
            "height": height,
            "corner_radius": radius,
            "font": font,
        },
    )
    border, hover = _OUTLINE_TONES[tone]
    idle_text = T.COLOR_TEXT if text_color is None else text_color
    button = _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color="transparent",
            hover_color=hover,
            text_color=idle_text,
            border_width=1,
            border_color=border,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )
    if not toggle:
        return button

    def set_toggled(on: bool) -> None:
        button.toggled = bool(on)
        if button.toggled:
            button.configure(
                fg_color=border,
                hover_color=border,
                text_color=T.COLOR_ACCENT_TEXT,
            )
        else:
            button.configure(
                fg_color="transparent",
                hover_color=hover,
                text_color=idle_text,
            )

    def get_toggled() -> bool:
        return bool(button.toggled)

    def flip() -> None:
        set_toggled(not button.toggled)
        callback = button._outline_command
        if callback is not None:
            callback()

    button.toggled = False
    button._outline_command = command
    button.set_toggled = set_toggled
    button.get_toggled = get_toggled
    button.configure(command=flip)
    return button


# ---- 复合按钮 ----

#: 复合按钮的整体宽高、主按钮宽度占比与菜单宽度（逻辑像素）。
_SPLIT_WIDTH = 100
_SPLIT_HEIGHT = 34
_SPLIT_RATIO = 0.7
_SPLIT_MENU_WIDTH = 132
#: 右侧展开箭头用的图标与边长。
_SPLIT_ARROW = "chevron-down"
_SPLIT_ARROW_SIZE = 13
#: 竖线离上下边缘的距离（逻辑像素）。
_SPLIT_DIVIDER_INSET = 8
#: 复合按钮的配色方案：名称 -> (底色, 悬停色, 文字色)。
_SPLIT_VARIANTS: Dict[str, tuple] = {
    "primary": (T.COLOR_ACCENT, T.COLOR_ACCENT_HOVER, T.COLOR_ACCENT_TEXT),
    "secondary": (T.COLOR_SOFT, T.COLOR_SOFT_HOVER, T.COLOR_TEXT),
    "danger": (T.COLOR_DANGER_SOFT, T.COLOR_DANGER_SOFT_HOVER, T.COLOR_DANGER),
}


def _split_palette(variant: str) -> tuple:
    """按名字取复合按钮的三档配色；名字不认识就报错并列出可选值。"""
    try:
        return _SPLIT_VARIANTS[str(variant)]
    except KeyError:
        names = "、".join(_SPLIT_VARIANTS)
        raise ValueError(f"未知的复合按钮样式 {variant!r}；可选：{names}") from None


@cached
def _half_round_image(width: int, height: int, radius: int, color: str, side: str):
    """画「只有外侧是圆角」的矩形，左右两半拼起来才像一个完整按钮。

    Pillow 延迟导入；返回共享缓存图，不要原地修改。
    """
    from PIL import Image, ImageDraw

    scale = 4
    box = (width * scale, height * scale)
    image = Image.new("RGBA", box, (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle(
        (0, 0, box[0] - 1, box[1] - 1), radius=radius * scale, fill=color
    )
    # 内侧的圆角铺一块实心矩形盖平，只留下外侧两个圆角
    if side == "left":
        pen.rectangle((max(0, box[0] - radius * scale), 0, box[0], box[1]), fill=color)
    else:
        pen.rectangle((0, 0, radius * scale, box[1]), fill=color)
    return image.resize((width, height), Image.LANCZOS)


class SplitButton(Chainable, Enablable, ctk.CTkFrame):
    """复合按钮：左边主操作、右边展开箭头，中间一条竖线，整体看起来是一个按钮。

    点左半边执行 ``command``，点右半边弹出 ``items`` 里的菜单。

    参数:
        master: 父容器。
        text: 主按钮文字，默认「保存」。
        command: 主按钮点击回调，不接收参数。
        items: 箭头菜单项，写法 ``(文字, 回调)``、``("-",)`` 或直接 ``"-"`` 表示
            分隔线；第三项可选图标名，如 ``("删除", callback, "delete")``。
        width: 整体宽度（像素），默认 168。
        height: 整体高度（像素），默认 38。
        ratio: 主按钮占整体宽度的比例，默认 0.7（0.3 ~ 0.9）。
        radius: 圆角半径；不传和主按钮一致（``RADIUS_SMALL + 1``）。
        font: 字体规格，默认 :data:`tokens.FONT_BODY`。
        variant: 配色方案，``"primary"``（默认）/ ``"secondary"`` / ``"danger"``。
        fg_color: 覆盖方案里的底色；不传就用 ``variant`` 的。
        hover_color: 覆盖方案里的悬停色。
        text_color: 覆盖方案里的文字 / 箭头颜色。
        menu_width: 弹出菜单宽度（逻辑像素），默认 132。
        **kwargs: 透传给外层 ``CTkFrame``。

    示例::

        split = SplitButton(
            frame,
            "保存",
            lambda: save(),
            items=[("另存为", save_as), "-", ("删除", remove, "delete")],
            variant="secondary",   # 或其它的 "danger"
        )
        split.pack()
    """

    def __init__(
        self,
        master: tk.Misc,
        text: str = "保存",
        command: Command = None,
        *,
        items: Any = (),
        width: int = _SPLIT_WIDTH,
        height: int = _SPLIT_HEIGHT,
        ratio: float = _SPLIT_RATIO,
        radius: Optional[int] = None,
        font: T.FontSpec = T.FONT_BODY,
        variant: str = "primary",
        fg_color: Optional[ColorToken] = None,
        hover_color: Optional[ColorToken] = None,
        text_color: Optional[ColorToken] = None,
        menu_width: int = _SPLIT_MENU_WIDTH,
        **kwargs: Any,
    ) -> None:
        base_fg, base_hover, base_text = _split_palette(variant)
        self._text = str(text)
        self._command = command
        self._items: list = list(items)
        self._ratio = min(0.9, max(0.3, float(ratio)))
        self._radius = radius
        self._font = get_font(font)
        self._variant = str(variant)
        self._fg = base_fg if fg_color is None else fg_color
        self._hover = base_hover if hover_color is None else hover_color
        self._text_color = base_text if text_color is None else text_color
        self._menu_width = max(80, int(menu_width))
        self._enabled = True
        self._menu: Optional[ContextMenu] = None
        # 指针落在哪一半上："" / "main" / "arrow"
        self._hover_side = ""
        self._press_side = ""
        # 按下瞬间箭头菜单是否已经开着（用来做「再点一下关掉」）
        self._press_menu_open = False
        # 布局缓存：宽高变了才重建图元
        self._size = (0, 0)
        self._main_w = 0
        self._width_px = 0
        self._height_px = 0
        self._photos: list = []
        self._image_mode = True
        self._main_item: Optional[int] = None
        self._arrow_item: Optional[int] = None
        self._divider_item: Optional[int] = None
        self._text_item: Optional[int] = None
        self._icon_item: Optional[int] = None
        self._main_photo = None
        self._arrow_photo = None
        self._main_hover_photo = None
        self._arrow_hover_photo = None

        kwargs.setdefault("fg_color", "transparent")
        kwargs.setdefault("corner_radius", 0)
        super().__init__(
            master,
            width=max(60, int(width)),
            height=max(24, int(height)),
            **kwargs,
        )
        # 子控件是 place 上去的，别反向撑大容器
        self.pack_propagate(False)

        self._canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            bg=parent_bg(master),
        )
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._canvas.bind("<Button-1>", self._on_press)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        self._canvas.bind("<Motion>", self._on_motion)
        self._canvas.bind("<Leave>", self._on_leave)
        self._canvas.bind("<Configure>", self._on_configure)
        self._layout()

    # ---- 公共 API ----
    def get_text(self) -> str:
        """当前主按钮文字。"""
        return self._text

    def set_text(self, text: Any) -> "SplitButton":
        """改主按钮文字，返回自己。"""
        self._text = str(text)
        if self._text_item is not None:
            self._canvas.itemconfigure(self._text_item, text=self._text)
        return self

    def set_command(self, command: Command) -> "SplitButton":
        """换主按钮的点击回调，返回自己。"""
        self._command = command
        return self

    def click(self) -> "SplitButton":
        """以编程方式点一下主按钮，返回自己。"""
        if self._enabled and self._command is not None:
            self._command()
        return self

    def set_ratio(self, ratio: float) -> "SplitButton":
        """改主按钮宽度占比（0.3 ~ 0.9），立刻重画。"""
        self._ratio = min(0.9, max(0.3, float(ratio)))
        self._size = (0, 0)
        self._layout()
        return self

    def get_ratio(self) -> float:
        """当前主按钮宽度占比。"""
        return self._ratio

    def set_items(self, items: Any) -> "SplitButton":
        """整套替换箭头菜单项，返回自己；下次弹出时生效。"""
        self._items = list(items)
        return self

    def add_item(
        self,
        label: str,
        command: Command = None,
        *,
        icon: str = "",
    ) -> "SplitButton":
        """追加一项菜单项，返回自己；下次弹出时生效。"""
        if label == "-":
            self._items.append("-")
        else:
            self._items.append((label, command, icon))
        return self

    def set_variant(self, variant: str) -> "SplitButton":
        """整块换配色方案（``primary`` / ``secondary`` / ``danger``），立刻重画。"""
        self._fg, self._hover, self._text_color = _split_palette(variant)
        self._variant = str(variant)
        self._size = (0, 0)
        self._layout()
        return self

    def get_variant(self) -> str:
        """当前配色方案名。"""
        return self._variant

    def set_style(
        self,
        *,
        fg_color: Optional[ColorToken] = None,
        hover_color: Optional[ColorToken] = None,
        text_color: Optional[ColorToken] = None,
    ) -> "SplitButton":
        """换配色，传了的项才改，立刻重画。

        想做成次要按钮那样：``set_style(fg_color=T.COLOR_SOFT,
        hover_color=T.COLOR_SOFT_HOVER, text_color=T.COLOR_TEXT)``。
        """
        if fg_color is not None:
            self._fg = fg_color
        if hover_color is not None:
            self._hover = hover_color
        if text_color is not None:
            self._text_color = text_color
        self._size = (0, 0)
        self._layout()
        return self

    def set_size(self, width: int, height: Optional[int] = None) -> "SplitButton":
        """一次改宽高（逻辑像素）；只传宽度时高度不变，返回自己。"""
        self._set_dimensions(
            max(60, int(width)),
            None if height is None else max(24, int(height)),
        )
        return self

    def set_width(self, width: int) -> "SplitButton":
        """改整体宽度（逻辑像素），返回自己。"""
        self._set_dimensions(max(60, int(width)), None)
        return self

    def set_height(self, height: int) -> "SplitButton":
        """改整体高度（逻辑像素），返回自己。"""
        self._set_dimensions(None, max(24, int(height)))
        return self

    def apply_theme(self) -> None:
        """按当前令牌重刷颜色（切换外观后调用）。"""
        try:
            self._canvas.configure(bg=parent_bg(self.master))
        except tk.TclError:
            return
        self._size = (0, 0)
        self._layout()

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时整块变灰、点不动。"""
        self._enabled = bool(enabled)
        if not self._enabled:
            self._hover_side = ""
        self._size = (0, 0)
        self._layout()

    # ---- 颜色 ----
    def _fill_color(self) -> str:
        """未悬停时的底色；禁用压成描边色。"""
        return color_of(T.COLOR_BORDER_STRONG if not self._enabled else self._fg)

    def _hover_color(self) -> str:
        """悬停那一半的底色；禁用时和底色一样。"""
        return color_of(T.COLOR_BORDER_STRONG if not self._enabled else self._hover)

    def _text_hex(self) -> str:
        """文字与箭头颜色；禁用时压暗。"""
        return color_of(T.COLOR_FAINT if not self._enabled else self._text_color)

    # ---- 布局 ----
    def _on_configure(self, _event: tk.Event) -> None:
        self._layout()

    def _layout(self) -> None:
        """按 canvas 实际尺寸重画两半、竖线、文字与箭头。"""
        canvas = self._canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width <= 1 or height <= 1 or (width, height) == self._size:
            return
        self._size = (width, height)
        scale = self._get_widget_scaling()

        base_radius = T.RADIUS_SMALL + 1 if self._radius is None else int(self._radius)
        radius = max(1, min(round(base_radius * scale), height // 2))
        main_w = max(1, min(width - 1, int(round(width * self._ratio))))
        self._main_w = main_w
        self._width_px = width
        self._height_px = height

        canvas.delete("all")
        self._photos = []
        fill = self._fill_color()
        hover = self._hover_color()
        self._main_photo = self._shape(main_w, height, radius, fill, "left")
        self._arrow_photo = self._shape(width - main_w, height, radius, fill, "right")
        self._main_hover_photo = self._shape(main_w, height, radius, hover, "left")
        self._arrow_hover_photo = self._shape(
            width - main_w, height, radius, hover, "right"
        )

        self._image_mode = self._main_photo is not None
        if self._image_mode:
            self._main_item = canvas.create_image(
                0, 0, anchor="nw", image=self._main_photo
            )
            self._arrow_item = canvas.create_image(
                main_w, 0, anchor="nw", image=self._arrow_photo
            )
        else:
            # 没有 Pillow：退化成方角块，功能不受影响
            self._main_item = canvas.create_rectangle(
                0, 0, main_w, height, fill=fill, outline=""
            )
            self._arrow_item = canvas.create_rectangle(
                main_w, 0, width, height, fill=fill, outline=""
            )

        inset = max(1, round(_SPLIT_DIVIDER_INSET * scale))
        self._divider_item = canvas.create_rectangle(
            main_w - 1,
            inset,
            main_w,
            height - inset,
            fill=blend_hex(fill, self._text_hex(), 0.32),
            outline="",
        )
        self._text_item = canvas.create_text(
            main_w / 2,
            height / 2,
            text=self._text,
            font=self._font,
            fill=self._text_hex(),
        )
        self._icon_item = self._make_arrow(main_w, width, height)
        self._paint()

    def _shape(
        self, width: int, height: int, radius: int, color: str, side: str
    ) -> Optional[Any]:
        """生成半圆角底图；没有 Pillow 时返回 ``None``。"""
        try:
            from PIL import ImageTk

            image = _half_round_image(
                max(1, width), max(1, height), radius, color, side
            )
            photo = ImageTk.PhotoImage(image)
        except Exception:  # noqa: BLE001 - 缺 Pillow 时退回方块
            return None
        self._photos.append(photo)
        return photo

    def _make_arrow(self, main_w: int, width: int, height: int) -> int:
        """在右半区中间画展开箭头；没有图标资源时退回文字三角。"""
        center_x = main_w + (width - main_w) / 2
        center_y = height / 2
        photo = None
        try:
            from .icons import icon

            color = self._text_hex()
            image = icon(
                _SPLIT_ARROW, _SPLIT_ARROW_SIZE, color=color, dark_color=color
            )
            photo = image.create_scaled_photo_image(
                self._get_widget_scaling(), self._get_appearance_mode()
            )
        except Exception:  # noqa: BLE001 - 缺图标时用字符凑
            photo = None
        if photo is None:
            return self._canvas.create_text(
                center_x,
                center_y,
                text="▾",
                font=self._font,
                fill=self._text_hex(),
            )
        self._photos.append(photo)
        return self._canvas.create_image(
            center_x, center_y, anchor="center", image=photo
        )

    def _paint(self) -> None:
        """按悬停状态换两半的底图，并更新鼠标指针。"""
        if self._main_item is None:
            return
        canvas = self._canvas
        main_hover = self._enabled and self._hover_side == "main"
        arrow_hover = self._enabled and self._hover_side == "arrow"
        if self._image_mode:
            canvas.itemconfigure(
                self._main_item,
                image=self._main_hover_photo if main_hover else self._main_photo,
            )
            canvas.itemconfigure(
                self._arrow_item,
                image=self._arrow_hover_photo if arrow_hover else self._arrow_photo,
            )
        else:
            base = self._fill_color()
            canvas.itemconfigure(
                self._main_item, fill=self._hover_color() if main_hover else base
            )
            canvas.itemconfigure(
                self._arrow_item, fill=self._hover_color() if arrow_hover else base
            )
        canvas.configure(cursor="hand2" if self._enabled else "")

    # ---- 交互 ----
    def _side_at(self, x: int) -> str:
        """横坐标落在主按钮还是箭头上。"""
        return "main" if x < self._main_w else "arrow"

    def _on_press(self, event: tk.Event) -> None:
        """记下按在哪一半，以及按下瞬间菜单是不是开着。

        这里不要返回 ``"break"``：菜单是靠顶层窗口的 ``<Button-1>`` 收起
        「点到外面就关」的，事件被挡住的话菜单会一直挂在上面。
        """
        if not self._enabled:
            return
        self._press_side = self._side_at(event.x)
        self._press_menu_open = self._menu is not None and self._menu.visible

    def _on_release(self, event: tk.Event) -> None:
        """松开时触发：记忆按下的是哪一半，划出去再松开不算。"""
        side = self._press_side
        menu_open = self._press_menu_open
        self._press_side = ""
        self._press_menu_open = False
        if not self._enabled or not side or self._side_at(event.x) != side:
            return
        if side == "main":
            if self._command is not None:
                self._command()
        elif not menu_open:
            # 菜单本来开着的话，这一下按下时已经被「点外面收起」关掉了，别再重开
            self._open_menu()

    def _on_motion(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        side = self._side_at(event.x)
        if side != self._hover_side:
            self._hover_side = side
            self._paint()

    def _on_leave(self, _event: Optional[tk.Event] = None) -> None:
        if self._hover_side:
            self._hover_side = ""
            self._paint()

    def _open_menu(self) -> None:
        """在按钮下方弹出箭头菜单；右边缘和按钮右边缘对齐。"""
        if not self._items:
            return
        menu = ContextMenu(self, width=self._menu_width)
        for entry in self._items:
            if isinstance(entry, str):
                if entry == "-":
                    menu.add_separator()
                else:
                    menu.add_command(entry, None)
                continue
            label = str(entry[0])
            callback = entry[1] if len(entry) > 1 else None
            icon_name = str(entry[2]) if len(entry) > 2 else ""
            menu.add_command(label, callback, icon=icon_name)
        self._menu = menu
        # 菜单宽度要按它算出来的实际宽度对齐，否则右边会多探出一截
        root = self.winfo_toplevel()
        try:
            scale = root._get_window_scaling() or 1.0
        except Exception:  # noqa: BLE001 - 不是 CTk 顶层窗口
            scale = 1.0
        width_px = round(menu.measure_width() * scale)
        x = self.winfo_rootx() + self.winfo_width() - width_px
        y = self.winfo_rooty() + self.winfo_height() + max(2, round(4 * scale))
        menu.show(int(x), int(y), source=self)

    def destroy(self) -> None:
        if self._menu is not None:
            with contextlib.suppress(Exception):
                self._menu.close(animate=False)
            self._menu = None
        super().destroy()


class FlatButton(Chainable, _ButtonBase, ctk.CTkButton):
    """卡片里的小号圆角按钮（复制 / 显示 / 详情）。

    宽度按文字实测宽度算，不浪费横向空间也不会挤掉文字；颜色取当前外观单值，
    所以深浅色切换后需要重新创建才能刷新。
    """

    def __init__(
        self,
        master: tk.Misc,
        text: str,
        command: Command = None,
        *,
        bg: Optional[ColorToken] = None,
        hover: Optional[ColorToken] = None,
        fg: Optional[ColorToken] = None,
        font: Any = _UNSET,
        padx: int = 8,
        pady: int = 0,
        radius: int = _UNSET,
    ) -> None:
        """创建按文字宽度自适应的微型按钮。

        参数:
            master: 父容器。
            text: 按钮文字；宽度由它决定。
            command: 点击回调，不接收参数。
            bg: 底色，默认 ``tokens.COLOR_SOFT``。
            hover: 悬停底色，默认 ``tokens.COLOR_SOFT_HOVER``。
            fg: 文字颜色，默认 ``tokens.COLOR_TEXT``。
            font: 字体规格；不传用 ``defaults.BUTTON_FLAT["font"]``，默认 ``FONT_MICRO``。
            padx: 文字左右各留的空白（像素），默认 8。
            pady: 文字上下各留的空白（像素），默认 0。
            radius: 圆角半径；不传用 ``defaults.BUTTON_FLAT["corner_radius"]``。
        """
        resolved = _resolve_group(
            BUTTON_FLAT, {"font": font, "corner_radius": radius}
        )
        f = resolved["font"]
        if isinstance(f, ctk.CTkFont):
            measure = f
            button_font = f
        else:
            measure = _measurer(f)
            button_font = get_font(f)
        super().__init__(
            master,
            text=text,
            command=command,
            width=measure.measure(text) + padx * 2,
            # 字号本身已很小，再把行高收紧 3px，按钮高度约为 SecondaryButton 的一半。
            height=max(16, measure.metrics("linespace") - 3 + pady * 2),
            corner_radius=resolved["corner_radius"],
            border_spacing=BUTTON_FLAT.get("border_spacing", 6),
            font=button_font,
            fg_color=bg if bg is not None else T.COLOR_SOFT,
            hover_color=hover if hover is not None else T.COLOR_SOFT_HOVER,
            text_color=fg if fg is not None else T.COLOR_TEXT,
        )


class SoftButton(FlatButton):
    """更安静的小按钮：灰字、更窄的内边距（复制 / 显示 / 收起）。

    比 :class:`FlatButton` 再窄一圈（字号相同、左右留白更小），适合一排并列的次级操作或工具条。
    """

    def __init__(self, master: tk.Misc, text: str, command: Command = None) -> None:
        """创建灰字小按钮。

        参数:
            master: 父容器。
            text: 按钮文字。
            command: 点击回调，不接收参数。

        字体 / 圆角可以通过 ``defaults.BUTTON_SOFT`` 全局覆盖。
        """
        super().__init__(
            master,
            text,
            command,
            fg=T.COLOR_MUTED,
            padx=4,
            pady=0,
            font=_resolve_group(BUTTON_SOFT, {"font": _UNSET})["font"],
            radius=_resolve_group(BUTTON_SOFT, {"corner_radius": _UNSET})["corner_radius"],
        )


#: 文字链接的颜色：色调 -> 文字色（不传 tone 时用正文色）。
_LINK_TONES: Dict[str, ColorToken] = {
    "accent": T.COLOR_ACCENT,
    "neutral": T.COLOR_MUTED,
    "danger": T.COLOR_DANGER,
}


def LinkButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    tone: Optional[str] = None,
    hover: bool = True,
    font: T.FontSpec = T.FONT_SMALL,
) -> "CTkButton":
    """文字链接：默认就是正文文字色，``tone`` 才换主色 / 灰 / 红。

    适合「忘记密码？」「查看详情」「删除账号」这类不需要按钮边框的动作。
    不传 ``tone`` 时就是一段可点的文字，不抢视线；要强调或警示再给色调。

    参数:
        master: 父容器。
        text: 链接文字。
        command: 点击回调，不接收参数。
        tone: ``None``（默认，正文文字色）/ ``"accent"``（主色）/
            ``"neutral"``（灰色）/ ``"danger"``（红色）。
        hover: 悬停时是否出现浅背景，默认 ``True``；``False`` 时鼠标移上去也不变色。
        font: 字体规格，默认 :data:`tokens.FONT_SMALL`。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    if tone is None:
        color = T.COLOR_TEXT
    else:
        color = _LINK_TONES.get(tone)
        if color is None:
            raise ValueError(
                'tone 只能是 None、"accent"、"neutral" 或 "danger"'
            )
    return CTkButton(
        master,
        text=text,
        command=command,
        width=_measurer(font).measure(text) + 12,
        height=26,
        corner_radius=T.RADIUS_SMALL - 2,
        font=get_font(font),
        fg_color="transparent",
        # CTk 的 hover_color 不接受 "transparent"，用卡片底色代替，视觉上就是不铺背景。
        hover_color=T.COLOR_HOVER_FAINT if hover else T.COLOR_CARD,
        text_color=color,
        border_width=0,
    )


class IconButton(ctk.CTkLabel):
    """纯图标按钮：正方形、无底色，只显示一个图标。

    背景由 ``size`` 决定，图标由 ``icon_size`` 决定；``size`` 小于 ``icon_size``
    时图标会被裁掉，尽量保持 ``size >= icon_size + 4``。

    参数:
        master: 父容器。
        name: 图标名，见 :func:`icons.icon_names`。
        command: 点击回调，不接收参数。
        size: 背景边长，默认 32。
        icon_size: 图标边长，默认 16。
        tone: ``"neutral"``（默认）或 ``"danger"``，只影响悬停底色。
    """

    def __init__(
        self,
        master: tk.Misc,
        name: str,
        command: Command = None,
        *,
        size: int = 32,
        icon_size: int = 16,
        tone: str = "neutral",
    ) -> None:
        from .icons import icon

        self._command = command
        self._icon_name = name
        self._icon_size = icon_size
        self._hover_color = (
            T.COLOR_DANGER_SOFT if tone == "danger" else T.COLOR_HOVER_FAINT
        )
        super().__init__(
            master,
            text="",
            image=icon(name, icon_size),
            width=size,
            height=size,
            fg_color="transparent",
            corner_radius=T.RADIUS_SMALL,
            cursor="hand2",
        )
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def set_icon(self, name: str, *, size: Optional[int] = None) -> "IconButton":
        """换图标；``size`` 省略时沿用上一次的图标边长。"""
        from .icons import icon

        if size is not None:
            self._icon_size = size
        self._icon_name = name
        self.configure(image=icon(name, self._icon_size))
        return self

    def set_command(self, command: Command) -> "IconButton":
        """换点击回调。"""
        self._command = command
        return self

    def _on_click(self, _event: Any = None) -> None:
        if self._command is not None:
            self._command()

    def _on_enter(self, _event: Any = None) -> None:
        self.configure(fg_color=self._hover_color)

    def _on_leave(self, _event: Any = None) -> None:
        self.configure(fg_color="transparent")
