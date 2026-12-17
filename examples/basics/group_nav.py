"""按钮组侧边栏外壳：分组导航 + 页面切换。

替代示例里的 ``SidebarNav``：左边是 ``SideGroupBar`` 分组按钮，
右边用 ``PageSwitcher`` 承载页面；页面仍然按需创建。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Callable, Mapping, Optional, Sequence

import customtkinter as ctk

from ctk_kit import (
    CTkLabel,
    Frame,
    PageRebuilder,
    PageSwitcher,
    Scrollable,
    SideGroupBar,
    tokens as T,
)
from ctk_kit.fonts import get_font
from ctk_kit.theme import color_of


class _RebuilderBackend:
    """把 ``PageRebuilder`` 适配成 ``PageSwitcher`` 后端。

    复用侧边栏那套成熟实现：place 叠放不闪、惰性建页、相邻页后台预建。
    """

    def __init__(
        self,
        host: tk.Misc,
        specs: Mapping[str, Callable[[tk.Misc], tk.Misc]],
    ) -> None:
        self._host = host
        self._specs = dict(specs)
        self._order = list(specs)
        self.rebuilder = PageRebuilder(host, self._factory, self._order)

    def _factory(self, name: str) -> tk.Misc:
        """按页面名建页，页面容器就是传入的 spec 的 master。"""
        return self._specs[name](self._host)

    def add(self, key: str, page: Any) -> None:
        """页面已在构造时全部登记，这里不需要重复管理。"""

    def default_key(self) -> Optional[str]:
        """不指定时显示第一页。"""
        return self._order[0] if self._order else None

    def show(self, key: str) -> tk.Misc:
        """显示某一页；配色过期、还没建页都由 PageRebuilder 处理。"""
        return self.rebuilder.show(key)

    def prewarm(self, names: Sequence[str]) -> None:
        """后台按时间片预建相邻页。"""
        self.rebuilder.prewarm(names)


class GroupedNav(ctk.CTkFrame):
    """分组侧边栏 + 页面容器。

    参数:
        master: 父容器。
        title: 侧栏标题。
        subtitle: 标题下的副标题，传空字符串不显示。
        items: ``SideGroupBar`` 的分组项，写法 ``("组名", [子项...], "图标")``。
        pages: 页面名 → 页面类（可调用，参数是页面容器）。
        width: 侧栏宽度（逻辑像素），默认 200。
        footer: 侧栏底部构建函数，参数是底部容器。
        initial: 初始页面名。
        gap: 分组按钮之间、展开内容与相邻按钮之间的纵向间距，默认 1。
        item_height: 分组行与子项行的高度，默认 32。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        title: str,
        items: Sequence[Sequence[Any]],
        pages: Mapping[str, Callable[[tk.Misc], tk.Misc]],
        subtitle: str = "",
        width: int = 200,
        footer: Optional[Callable[[tk.Misc], None]] = None,
        initial: Optional[str] = None,
        gap: int = 1,
        item_height: int = 32,
    ) -> None:
        super().__init__(master, fg_color=T.COLOR_BG, corner_radius=0)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        # ---- 左侧栏 ----
        self._sidebar = ctk.CTkFrame(
            self,
            width=width,
            corner_radius=0,
            fg_color=T.COLOR_SIDE,
            bg_color=T.COLOR_SIDE,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        # 子控件是 pack 进来的，必须关 pack 传播，width 才会按设定生效
        self._sidebar.pack_propagate(False)

        head = Frame(self._sidebar, fg_color="transparent")
        head.pack(fill="x", padx=0, pady=(18, 12))
        self._title = CTkLabel(
            head,
            text=title,
            anchor="w",
            text_color=T.COLOR_TEXT,
            font=get_font((T.FONT_NAME, 16, "bold")),
        )
        self._title.pack(fill="x")
        self._subtitle = None
        if subtitle:
            self._subtitle = CTkLabel(
                head,
                text=subtitle,
                anchor="w",
                text_color=T.COLOR_MUTED,
                font=get_font((T.FONT_NAME, 11)),
            )
            self._subtitle.pack(fill="x", pady=(2, 0))

        # 底部账号行先占位，中间的分组栏再吃掉剩余高度
        if footer is not None:
            holder = Frame(self._sidebar, fg_color="transparent")
            holder.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
            footer(holder)

        # 中间的分组栏放进滚动容器：全部分组展开时也能滚动点到底部
        self._scroll = Scrollable(self._sidebar, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=(10,0), pady=(0, 8))

        self.bar = SideGroupBar(
            self._scroll,
            items,
            value=initial,
            width=max(80, width - 44),
            gap=gap,
            item_height=item_height,
        )
        self.bar.pack(fill="x", padx=(0, 4), pady=(0, 8))

        # ---- 右侧 1px 分隔线 + 页面容器 ----
        self._divider = tk.Frame(
            self, bg=color_of(T.COLOR_BORDER), width=1, bd=0, highlightthickness=0
        )
        self._divider.grid(row=0, column=1, sticky="ns",pady=(0,25))

        self._host = ctk.CTkFrame(
            self, fg_color=T.COLOR_BG, corner_radius=0
        )
        self._host.grid(row=0, column=2, sticky="nsew")

        # 所有页面统一内边距，避免卡片贴着窗口边缘
        self._content = Frame(self._host, fg_color="transparent")
        self._content.pack(fill="both", expand=True, padx=20, pady=16)

        self._backend = _RebuilderBackend(self._content, pages)
        self.switcher = PageSwitcher(
            backend=self._backend, on_switch=lambda *_args: self._warm_neighbors()
        )
        for name, page_class in pages.items():
            self.switcher.add(
                name, lambda cls=page_class: cls(self._content)
            )

        self._order = [
            name for _group, children, _icon in items for name, _child_icon in children
        ]
        self.switcher.bind(self.bar)
        self.switcher.show(initial or next(iter(pages), None))

    def _warm_neighbors(self) -> None:
        """切页后让 PageRebuilder 在后台逐页预建：先相邻页，再其余页。"""
        current = self.current
        if current not in self._order:
            return
        index = self._order.index(current)
        names: list[str] = []
        for offset in (1, -1):
            neighbor = index + offset
            if 0 <= neighbor < len(self._order):
                names.append(self._order[neighbor])
        names += [
            name for name in self._order if name != current and name not in names
        ]
        self._backend.prewarm(names)


    # ---- 公共 API ----
    def show(self, name: Optional[str] = None) -> tk.Misc:
        """切到 ``name`` 页；不传时显示当前页。"""
        return self.switcher.show(name)

    @property
    def current(self) -> Optional[str]:
        """当前页面名。"""
        return self.switcher.current

    def apply_theme(self, _mode: Optional[str] = None) -> None:
        """外观 / 配色变化后重刷侧栏外壳与分组按钮底色。"""
        self.configure(fg_color=T.COLOR_BG)
        self._sidebar.configure(fg_color=T.COLOR_SIDE, bg_color=T.COLOR_SIDE)
        self._divider.configure(bg=color_of(T.COLOR_BORDER))
        self._host.configure(fg_color=T.COLOR_BG)
        self._title.configure(text_color=T.COLOR_TEXT)
        if self._subtitle is not None:
            self._subtitle.configure(text_color=T.COLOR_MUTED)
        self.bar.apply_theme()
