"""带大/小标题和翻页按钮的侧边栏，连同页面管理一起封装。

页面由 :class:`ctk_kit.pages.PageRebuilder` 管理：切页只换层级，切外观只重建当前页。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Callable, Dict, Mapping, Optional, Tuple, Union

import customtkinter as ctk

from . import tokens as T
from .branding import dim_image, logo_path
from .buttons import SecondaryButton
from .fonts import get_font
from .layout import Scrollable
from .page_switcher import PageSwitcher
from .pages import PageRebuilder
from .styles import style_of
from .theme import apply_appearance_fast

__all__ = ["SidebarNav"]


# 建页函数：给父容器，返回一个已建好的页面。
PageBuilder = Callable[[tk.Misc], tk.Misc]

# 拖窗口时冻结布局，停手这么久后才重排（毫秒）；要长于一帧重排的耗时。
_THAW_MS = 320

# 切页后隔这么久预建相邻页（毫秒），避开当前页首帧上屏与分帧构建。
_PREWARM_MS = 140

# 切外观时外壳先换色，当前页重建推迟一帧，避免整窗僵住；连续切换只留最后一次。
_APPEARANCE_MS = 16


# 同尺寸 logo 只加载一次：CTkImage 可多控件共用，省掉重复打开、压暗、缩放。
_LOGO_CACHE: Dict[Tuple[str, int, Optional[float]], Any] = {}


def _load_logo(spec: Union[bool, str], size: int, dim: Optional[float] = None):
    """把 ``logo`` 参数变成 ``CTkImage``：``True`` 用内置图，``False`` 不显示。

    传字符串时读自定义图片；用 ``CTkImage`` 才能在 HighDPI 下跟着缩放。
    ``dim`` 是预压暗比例，默认 0.25，用来抵消玻璃合成那层白。
    """
    if spec is False or not spec:
        return None

    from PIL import Image

    path = logo_path(size) if spec is True else spec
    key = (path, size, dim)
    cached = _LOGO_CACHE.get(key)
    if cached is not None:
        return cached

    image = dim_image(Image.open(path).convert("RGBA"), dim)
    result = ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))
    _LOGO_CACHE[key] = result
    return result


def _repaint_subtree(widget: tk.Misc, mode: str) -> None:
    """让子树里已有的 CTk 控件换到指定外观，只重绘、不重建。

    ``apply_appearance_fast`` 会跳过已有控件，调用方塞进 footer 的控件不在
    ``apply_theme`` 流程里，这里补一次。
    """
    for child in widget.winfo_children():
        setter = getattr(child, "_set_appearance_mode", None)
        if callable(setter):
            try:
                setter(mode)
            except tk.TclError:
                return
        _repaint_subtree(child, mode)


class _RebuilderBackend:
    """把 :class:`PageRebuilder` 适配成 ``PageSwitcher`` 的页面后端。

    页面仍由 PageRebuilder 建、摆、预建、按外观重建；切换器只负责
    「哪个来源控件切到哪个 key」和状态同步，两边职责分开。
    """

    def __init__(self, rebuilder: PageRebuilder) -> None:
        self._rebuilder = rebuilder

    def add(self, key: Any, page: Any) -> None:
        """页面由 ``SidebarNav.pages`` / ``add_page`` 注册，这里不支持。"""
        raise TypeError("SidebarNav 的页面请用 pages 或 add_page 注册")

    def show(self, key: str) -> tk.Misc:
        return self._rebuilder.show(key)

    def default_key(self) -> Optional[str]:
        pages = self._rebuilder.pages
        return pages[0] if pages else None


class SidebarNav(ctk.CTkFrame):
    """侧边栏导航 + 页面容器。

    参数:
        master: 父容器，通常是 ``App`` 根窗口。
        title: 侧边栏顶部的大标题。
        pages: 页面名到建页函数的映射，顺序即导航顺序；建页函数收容器返回页面。
        subtitle: 大标题下的小字，可放版本号或一句话说明。
        logo: ``True`` 用内置图，``False`` 不显示，字符串为自定义路径；默认 ``True``。
        logo_size: 图标边长（逻辑像素），默认 32。
        width: 侧边栏宽度；``0``~``1`` 的小数按自身宽度比例，其余为逻辑像素；默认 200。
        padding: 页面区四周留白 ``(水平, 垂直)``，默认 ``(16, 16)``。
        bottom_pages: 放在侧边栏底部、不进导航列表的页面（如「设置」）；默认空。
        hidden_pages: 只登记、不生成按钮的页面（如「个人中心」），``show`` 仍可切换。
        footer: 底部按钮上方的自定义区域，参数是底部容器；默认空。
        bottom_width: 底部按钮宽度（逻辑像素），默认 176。
        initial: 启动后直接显示的页面名；不传取 ``pages`` 第一页。
        divider: 是否在侧边栏与页面区间画 1px 分隔线；默认 ``True``。
        on_change: 每次切页后调用，参数是新的页面名。
        on_hide: 页面被切走时的回调，参数是该页面容器。
        **kwargs: 其余参数交给 ``CTkFrame``。

    注意:
        拖动窗口边缘时页面区冻结旧尺寸，松手约 320 ms 后按新尺寸重排一次。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        title: str,
        pages: Mapping[str, PageBuilder],
        subtitle: str = "",
        logo: Union[bool, str] = True,
        logo_size: int = 32,
        logo_dim: Optional[float] = None,
        width: Union[int, float] = 200,
        padding: Tuple[int, int] = (16, 16),
        bottom_pages: Optional[Mapping[str, PageBuilder]] = None,
        hidden_pages: Optional[Mapping[str, PageBuilder]] = None,
        footer: Optional[Callable[[ctk.CTkFrame], None]] = None,
        bottom_width: int = 176,
        initial: Optional[str] = None,
        divider: bool = True,
        on_change: Optional[Callable[[str], None]] = None,
        on_hide: Optional[Callable[[tk.Misc], None]] = None,
        **kwargs: Any,
    ) -> None:
        """建侧边栏与页面容器；只创建当前页，其余页等切过去再建。"""
        if not pages and not bottom_pages:
            raise ValueError("pages 不能为空")

        kwargs.setdefault("fg_color", T.COLOR_BG)
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, **kwargs)

        bottom_pages = dict(bottom_pages or {})
        hidden_pages = dict(hidden_pages or {})
        self._builders: Dict[str, PageBuilder] = {
            **dict(pages),
            **bottom_pages,
            **hidden_pages,
        }
        self._names: list[str] = (
            list(pages) + list(bottom_pages) + list(hidden_pages)
        )
        self._nav_names: list[str] = list(pages)
        self._bottom_pages = bottom_pages
        self._bottom_width = bottom_width
        self._on_change = on_change
        self._width = width
        self._padding = padding
        self._show_divider = bool(divider)
        self._buttons: Dict[str, ctk.CTkButton] = {}
        self._bottom_buttons: Dict[str, ctk.CTkButton] = {}
        # 上一次高亮的导航按钮：切页时只刷变化的那两个，外观切换才全量重刷。
        self._painted_name: Optional[str] = None

        # 拖动窗口时冻结页面区：只动窗口，松手后再按新尺寸重排。
        self._frozen = False
        self._thaw_job: Optional[str] = None
        self._last_window_size: Tuple[int, int] = (0, 0)

        # 列 0 是侧边栏，列 1 是分隔线（固定 1px），列 2 才是页面区。
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- 侧边栏 ----
        # 比例模式下先按 200 建，真实宽度由 _sync_sidebar_width 定
        self.sidebar = ctk.CTkFrame(
            self,
            width=width if isinstance(width, int) else 200,
            corner_radius=0,
            fg_color=T.COLOR_SIDE,
            bg_color=T.COLOR_SIDE,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # 用原生 tk.Frame 而非 CTkFrame：后者画圆角矩形，1px 宽时会一个像素都不画。
        self.divider: Optional[tk.Frame] = None
        if self._show_divider:
            self.divider = tk.Frame(
                self,
                width=1,
                bd=0,
                highlightthickness=0,
                bg=style_of("sidebar", "divider")["fg_color"],
            )
            # 底部留 20 逻辑像素，线不要顶到窗口下沿。
            gap = max(0, int(30 * self._window_scale()))
            self.divider.grid(row=0, column=1, sticky="ns", pady=(0, gap))

        # 顶部品牌区：logo 在左，大标题 / 小标题在右，两行字整体与 logo 垂直居中。
        self._logo_size = max(16, int(logo_size))
        self._logo = logo
        self._logo_dim = logo_dim
        self._logo_image = _load_logo(logo, self._logo_size, logo_dim)
        self._head = ctk.CTkFrame(
            self.sidebar, fg_color="transparent", bg_color=T.COLOR_SIDE
        )
        self._head.pack(fill="x", padx=18, pady=(22, 20))

        if self._logo_image is not None:
            self.logo_label = ctk.CTkLabel(
                self._head,
                text="",
                image=self._logo_image,
                width=self._logo_size,
                height=self._logo_size,
                fg_color="transparent",
                bg_color=T.COLOR_SIDE,
            )
            self.logo_label.pack(side="left", padx=(0, 10))

        self._title_box = ctk.CTkFrame(
            self._head, fg_color="transparent", bg_color=T.COLOR_SIDE
        )
        self._title_box.pack(side="left", fill="x", expand=True)

        self.title_label = ctk.CTkLabel(
            self._title_box,
            text=title,
            font=get_font((T.FONT_NAME, 16, "bold")),
            text_color=T.COLOR_TEXT,
            bg_color=T.COLOR_SIDE,
            anchor="w",
        )
        self.title_label.pack(fill="x")

        self.subtitle_label = ctk.CTkLabel(
            self._title_box,
            text=subtitle,
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
            bg_color=T.COLOR_SIDE,
            anchor="w",
        )
        self.subtitle_label.pack(fill="x", pady=(1, 0))

        # 导航区套滚动容器：窗口矮时露滚动条，不把按钮压扁或溢出。
        self.nav_scroll = Scrollable(
            self.sidebar,
            fg_color="transparent",
            bg_color=T.COLOR_SIDE,
            corner_radius=0,
        )
        # 关掉「子控件撑大父容器」，导航区才会占满剩余高度、超出时交给滚动条。
        self.sidebar.pack_propagate(False)
        self.nav_scroll.pack(fill="both", expand=True)

        for name in self._nav_names:
            self._add_nav_button(name)

        # 底部：先放自定义区域（例如账号头像），再放「设置」这类按钮。
        if self._bottom_pages or footer is not None:
            bottom = self._ensure_bottom()
            if footer is not None:
                footer(bottom)
            for name in self._bottom_pages:
                self._add_bottom_button(name)

        # ---- 页面区 ----
        self.content = ctk.CTkFrame(self, fg_color=T.COLOR_BG, corner_radius=0)
        self.content.grid(row=0, column=2, sticky="nsew")

        # 再套一层留页面边距；用 place 不用 pack，拖动时才能把页面区钉在旧尺寸。
        self.body = ctk.CTkFrame(self.content, fg_color="transparent")
        self._place_body()

        self.rebuilder = PageRebuilder(
            self.body,
            self._create_page,
            self._names,
            on_hide=on_hide,
            first_of=self._first_of,
        )
        # 切页核心交给 PageSwitcher：页面生命周期仍在 PageRebuilder，
        # 侧边栏按钮、外部分段控件都只作为切换器的一个来源。
        self.switcher = PageSwitcher(
            backend=_RebuilderBackend(self.rebuilder),
            on_switch=self._on_page_shown,
        )
        # 启动只建当前页，其余页交给 _prewarm_neighbours 空闲补建，窗口更快显示。
        self._prewarm_job: Optional[str] = None
        # 切换外观后排队的「重建当前页」任务：连续切换只保留最后一次。
        self._appearance_job: Optional[str] = None
        # 置 False 就完全不做后台预建（示例里用环境变量关掉，方便单页调试）。
        self._warm_enabled = True
        self.show(initial if initial is not None else self._names[0])

        # CTkBaseClass 禁用了 bind，这里直接走 tkinter 绑定，尺寸变化时重算宽度。
        tk.Misc.bind(self, "<Configure>", self._on_configure, "+")
        # 页面区尺寸变化时跟着摆一次；拖动冻结期间跳过。
        tk.Misc.bind(self.content, "<Configure>", self._on_content_configure, "+")
        self.update_idletasks()
        self._sync_sidebar_width()
        self._place_body()
        # 构造时窗口可能还没 mapped，content 尺寸要等首帧；再补一次。
        self.after(1, self._place_body)

    # ---- 按钮 ----

    def _ensure_bottom(self) -> ctk.CTkFrame:
        """确保底部分区存在（构造时没有底部页、后来动态加页才需要建）。"""
        bottom = getattr(self, "bottom", None)
        if bottom is None:
            bottom = ctk.CTkFrame(
                self.sidebar, fg_color="transparent", bg_color=T.COLOR_SIDE
            )
            bottom.pack(side="bottom", fill="x", padx=12, pady=(0, 16))
            self.bottom = bottom
        return bottom

    def _add_nav_button(self, name: str) -> ctk.CTkButton:
        """建一个导航按钮并挂到侧边栏（构造与动态加页共用）。"""
        button = ctk.CTkButton(
            self.nav_scroll,
            text=name,
            height=38,
            corner_radius=T.RADIUS_SMALL,
            anchor="w",
            font=get_font(T.FONT_BODY),
            fg_color="transparent",
            bg_color=T.COLOR_SIDE,
            hover_color=T.COLOR_SOFT,
            text_color=T.COLOR_MUTED,
            border_spacing=10,
            command=lambda key=name: self.show(key),
        )
        button.pack(fill="x", padx=10, pady=3)
        self._buttons[name] = button
        # 按下即切页，把建页耗时提前；bind 会同时绑画布与文字标签。
        # add="+" 保留自带按下动画，command 仍留给键盘激活。
        button.bind(
            "<ButtonPress-1>",
            lambda _event, key=name: self.show(key),
            add="+",
        )
        return button

    def _add_bottom_button(self, name: str) -> ctk.CTkButton:
        """建一个底部按钮并挂到底部分区（构造与动态加页共用）。"""
        button = SecondaryButton(
            self._ensure_bottom(),
            name,
            command=lambda key=name: self.show(key),
            width=self._bottom_width,
        )
        button.pack()
        self._bottom_buttons[name] = button
        return button

    # ---- 尺寸 ----

    def _window_scale(self) -> float:
        """当前窗口缩放：96 DPI 下是 1.0，150% 缩放是 1.5。

        不用 ``winfo_fpixels("1i")``：Tk 未必开了 DPI 感知，CTk 的
        ``_get_window_scaling()`` 才是实际生效值。
        """
        try:
            window = self.winfo_toplevel()
            getter = getattr(window, "_get_window_scaling", None)
            if callable(getter):
                return float(getter())
        except Exception:  # noqa: BLE001 - 窗口还没建好
            pass
        try:
            from customtkinter.windows.widgets.scaling.scaling_tracker import (
                ScalingTracker,
            )

            return float(ScalingTracker.get_window_scaling(self))
        except Exception:  # noqa: BLE001 - 版本不同
            return 1.0

    def _sync_sidebar_width(self, total_px: Optional[int] = None) -> None:
        """按 ``width`` 钉住侧边栏列宽。

        ``grid`` 的 ``minsize`` 吃物理像素，整数宽度先乘屏幕缩放；比例模式按当前物理宽度算。
        """
        if total_px is None:
            total_px = self.winfo_width()
        if isinstance(self._width, float) and 0 < self._width < 1:
            if total_px <= 1:
                return
            px = int(total_px * self._width)
        else:
            px = int(self._width * self._window_scale())
        self.grid_columnconfigure(0, minsize=max(1, px))

    def _on_configure(self, event: tk.Event) -> None:
        """窗口尺寸变化：重算侧边栏宽度，并冻结/解冻页面区。"""
        if event.widget is not self:
            return
        self._sync_sidebar_width(event.width)

        # 拖窗口时先冻结页面区：窗口继续变，页面保持旧尺寸，停手 320ms 后重排。
        size = (event.width, event.height)
        if self._frozen:
            if size == self._last_window_size:
                return
            self._last_window_size = size
            self._restart_thaw()
            return
        if not self._freeze_body():
            self._place_body()
            return
        self._last_window_size = size
        self._restart_thaw()

    def _on_content_configure(self, event: tk.Event) -> None:
        """页面区尺寸变化时重新摆页面容器；拖动冻结期间不动。"""
        if event.widget is not self.content:
            return
        if not self._frozen:
            self._place_body()

    def _place_body(self) -> None:
        """把页面容器摆进 ``content``，按 ``padding`` 留边。

        ``place`` 与 ``winfo_*`` 都是物理像素，可直接相减；冻结期间不更新。
        """
        if self._frozen:
            return
        width, height = self.content.winfo_width(), self.content.winfo_height()
        if width <= 1 or height <= 1:
            return
        pad_x, pad_y = self._padding
        # CTkBaseClass.place 不允许传 width/height，直接走 tkinter 的 Place。
        tk.Place.place(
            self.body,
            x=pad_x,
            y=pad_y,
            width=max(1, width - pad_x * 2),
            height=max(1, height - pad_y * 2),
        )

    def _freeze_body(self) -> bool:
        """把页面区钉在当前尺寸上，返回是否成功。"""
        if self._frozen:
            return True
        width, height = self.body.winfo_width(), self.body.winfo_height()
        if width <= 1 or height <= 1:
            return False
        self._frozen = True
        return True

    def _restart_thaw(self) -> None:
        """每来一次 ``<Configure>`` 就往后推一次解冻时间。"""
        if self._thaw_job is not None:
            try:
                self.after_cancel(self._thaw_job)
            except Exception:  # noqa: BLE001 - 控件正在销毁
                pass
        self._thaw_job = self.after(_THAW_MS, self._thaw_layout)

    def _thaw_layout(self) -> None:
        """停手后按新尺寸重排一次。"""
        self._thaw_job = None
        if not self._frozen:
            return
        self._frozen = False
        self._place_body()
        try:
            self.update_idletasks()
        except Exception:  # noqa: BLE001 - 控件正在销毁
            pass

    # ---- 页面 ----

    def _create_page(self, name: str) -> tk.Misc:
        """按页面名调用建页函数；名字不存在时列出可选项。"""
        try:
            builder = self._builders[name]
        except KeyError:
            raise ValueError(f"未知页面：{name!r}；可选 {list(self._names)}") from None
        return builder(self.body)

    def _first_of(self, name: str) -> int:
        """页面声明的 ``cards_first``；启动构建据此决定跳不跳过。"""
        builder = self._builders.get(name)
        try:
            return int(getattr(builder, "cards_first", 0) or 0)
        except (TypeError, ValueError):
            return 0

    def show(self, name: str) -> None:
        """显示某一页：切换本身交给 PageSwitcher，这里只做外壳联动。"""
        self.switcher.show(name)

    def _on_page_shown(self, name: str, page: tk.Misc) -> None:
        """切换器换页后：先让页面画出来，再刷导航高亮、回调和相邻页预建。"""
        # 先把已建部分画出来，分帧补建的卡片才有中间态，而非全部建完才刷新。
        try:
            self.update_idletasks()
        except tk.TclError:
            pass
        self._paint_nav(name)
        if self._on_change is not None:
            self._on_change(name)
        self._schedule_prewarm()

    # ---- 相邻预建 ----

    def _schedule_prewarm(self) -> None:
        """切页后在空闲时间预建相邻页；连续切页时只保留最后一次。"""
        job = getattr(self, "_prewarm_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        try:
            self._prewarm_job = self.after(_PREWARM_MS, self._prewarm_neighbours)
        except tk.TclError:
            self._prewarm_job = None

    def _prewarm_neighbours(self) -> None:
        """空闲时逐个建页：先相邻页，再其余按导航顺序。

        ``rebuilder.prewarm`` 串行执行；切页时由 :meth:`show` 取消重排，已建好的页会跳过。
        """
        self._prewarm_job = None
        if not getattr(self, "_warm_enabled", True):
            return
        names = list(self.rebuilder.pages)
        current = self.rebuilder.current
        if current not in names:
            return
        index = names.index(current)
        targets = []
        for offset in (1, -1):
            target = index + offset
            if 0 <= target < len(names):
                targets.append(names[target])
        targets.extend(name for name in names if name not in targets)
        self.rebuilder.prewarm(targets)

    def page(self, name: str) -> tk.Misc:
        """取某一页的容器；还没建出来就先建出来（但不显示）。"""
        return self.rebuilder.frame(name)

    def add_page(
        self, name: str, builder: PageBuilder, *, bottom: bool = False
    ) -> None:
        """动态加一页：建好按钮，页面等切过去时再建。

        参数:
            name: 页面名，不能与已有页面重名。
            builder: 建页函数，接收容器、返回页面。
            bottom: ``True`` 加到侧边栏底部，样式同 ``bottom_pages``；默认 ``False``。
        """
        if name in self._builders:
            raise ValueError(f"页面已存在：{name!r}；可选 {list(self._names)}")
        self._builders[name] = builder
        self._names.append(name)
        self.rebuilder.add_page(name)
        if bottom:
            self._bottom_pages[name] = builder
            self._add_bottom_button(name)
        else:
            self._nav_names.append(name)
            self._add_nav_button(name)
        self._paint_nav(self.rebuilder.current or "", force=True)

    def remove_page(self, name: str) -> None:
        """动态删一页：销毁导航按钮与页面容器。

        不能删正在显示的页；先 :meth:`show` 到别的页再删。

        参数:
            name: 页面名。

        异常:
            ValueError: 页面不存在，或它是当前唯一页面。
        """
        if name not in self._builders:
            raise ValueError(f"未知页面：{name!r}；可选 {list(self._names)}")
        if name == self.rebuilder.current:
            others = [key for key in self._names if key != name]
            if not others:
                raise ValueError("不能删除唯一的页面")
            self.show(others[0])
        self._builders.pop(name, None)
        if name in self._names:
            self._names.remove(name)
        if name in self._nav_names:
            self._nav_names.remove(name)
        self._bottom_pages.pop(name, None)
        button = self._buttons.pop(name, None)
        if button is None:
            button = self._bottom_buttons.pop(name, None)
        if button is not None:
            try:
                button.destroy()
            except Exception:  # noqa: BLE001 - 控件可能已经销毁
                pass
        if self._painted_name == name:
            self._painted_name = None
        self.rebuilder.remove_page(name)

    @property
    def current(self) -> Optional[str]:
        """当前显示的页面名。"""
        return self.rebuilder.current

    @property
    def frames(self) -> Dict[str, tk.Misc]:
        """页面名到已建容器的映射。"""
        return self.rebuilder.frames

    @property
    def names(self) -> Tuple[str, ...]:
        """全部页面名，按当前顺序（动态加页/删页后会变）。"""
        return tuple(self._names)

    # ---- 外观 ----

    def _paint_nav(
        self, active_name: str, *, force: bool = False, mode: Optional[str] = None
    ) -> None:
        """选中按钮用主色实底 + 白字，其余透明底灰字。

        切页只改前后两个按钮，重刷十来个 canvas 会明显拖慢；切外观时传 ``force=True`` 全刷。
        """
        if not force and active_name == self._painted_name:
            return
        previous = self._painted_name
        self._painted_name = active_name
        active = style_of("sidebar", "nav_active", mode)
        normal = style_of("sidebar", "nav_normal", mode)
        for key, button in self._buttons.items():
            if key == active_name:
                button.configure(**active)
            elif force or key == previous:
                button.configure(**normal)

    def apply_theme(self, mode: Optional[str] = None) -> None:
        """只刷外壳颜色（侧边栏、标题、导航、底部按钮），不重建页面。

        参数:
            mode: ``"light"`` / ``"dark"`` / ``"system"``；不传取当前外观。
                调用前须先切好全局外观，否则 CTk 的自动色对仍按旧外观取色。
        """
        shell = style_of("sidebar", "shell", mode)
        side = style_of("sidebar", "side", mode)

        self.configure(**shell)
        self.content.configure(**style_of("sidebar", "content", mode))
        self.body.configure(bg_color=shell["fg_color"])
        if self.divider is not None:
            self.divider.configure(bg=style_of("sidebar", "divider", mode)["fg_color"])
        self.sidebar.configure(**side)
        self._head.configure(fg_color="transparent", bg_color=side["bg_color"])
        self._title_box.configure(fg_color="transparent", bg_color=side["bg_color"])
        if self._logo_image is not None:
            self.logo_label.configure(bg_color=side["bg_color"])
        self.title_label.configure(**style_of("sidebar", "title", mode))
        self.subtitle_label.configure(**style_of("sidebar", "subtitle", mode))
        self._paint_nav(self.rebuilder.current or "", force=True, mode=mode)

        bottom = style_of("sidebar", "bottom", mode)
        for button in self._bottom_buttons.values():
            button.configure(**bottom)

        # footer 是调用方塞入的控件，外壳不知其内容，统一让子树里的 CTk 控件重绘。
        footer = getattr(self, "bottom", None)
        if footer is not None:
            _repaint_subtree(footer, "Light" if mode == "light" else "Dark")

    def _refresh_dim(self) -> None:
        """背景透明度变了：按新比例重画 logo。"""
        if self._logo_image is None:
            return
        self._logo_image = _load_logo(self._logo, self._logo_size, self._logo_dim)
        self.logo_label.configure(image=self._logo_image)

    def set_appearance_mode(self, mode: str) -> None:
        """切换外观：外壳立刻换色，当前页在下一帧重建。

        ``mode`` 取 ``"light"`` / ``"dark"`` / ``"system"``，语义同
        ``customtkinter.set_appearance_mode``。

        顺序很重要：先切全局外观、再刷外壳、最后重建页面；外壳没刷完就重建，
        页面里的 ``Scrollable`` 会留着旧外观的底色。

        注意:
            当前页重建推迟一帧，连续切换时后一次会取消前一次，只留最后一次。
        """
        window = self.winfo_toplevel()
        apply_appearance_fast(mode, window=window)

        # 外壳控件只 configure 换色，不销毁重建；页面内容仍按需重建。
        self.apply_theme(mode)

        # 其余页只标过期，切过去时再按新外观建；当前页稍后重建。
        self.rebuilder.mark_stale()
        current = self.rebuilder.current
        if current is None:
            return

        self._cancel_appearance_job()
        try:
            self._appearance_job = self.after(
                _APPEARANCE_MS, lambda name=current: self._rebuild_current(name)
            )
        except tk.TclError:
            self._rebuild_current(current)

    def _cancel_appearance_job(self) -> None:
        """取消还没执行的「重建当前页」，连续切换时只留最后一次。"""
        job = self._appearance_job
        self._appearance_job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass

    def _rebuild_current(self, name: str) -> None:
        """下一帧重建切外观时的当前页；期间切走了就交给 ``show`` 处理。"""
        self._appearance_job = None
        try:
            if name == self.rebuilder.current and name in self.rebuilder.stale:
                self.rebuilder.rebuild(name)
        except Exception:  # noqa: BLE001 - 页面正在销毁或窗口已关闭
            pass

    def toggle_appearance(self) -> None:
        """在深浅两套外观之间切换。"""
        mode = "light" if ctk.get_appearance_mode() == "Dark" else "dark"
        self.set_appearance_mode(mode)
