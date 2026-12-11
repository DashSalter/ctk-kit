"""页面切换核心：把「key → 页面」的切换和「来源控件 → key」的取值分开。

自己不带界面：SideGroup、Segmented、下拉、侧边栏都只是来源。页面放在哪里、
怎么建、换主题要不要重建，由可插拔的后端（PageBackend）决定：

- 默认后端 :class:`PackBackend`：``pack`` / ``pack_forget``，适合普通容器。
- ``SidebarNav`` 用 ``PageRebuilder`` 适配的后端：保留 place 叠放、惰性建页、
  相邻预建、换外观按页重建。
"""

from __future__ import annotations

import contextlib
import tkinter as tk
from typing import Any, Callable, Hashable, Optional, Protocol, runtime_checkable

__all__ = ["PageBackend", "PageSwitcher", "PackBackend"]

#: 从来源控件读出当前 key 的函数。
Reader = Callable[[Any], Hashable]
#: 换页后的回调：``(key, page)``。
SwitchHook = Optional[Callable[[Hashable, tk.Misc], None]]


@runtime_checkable
class PageBackend(Protocol):
    """页面后端：决定页面怎么创建、怎么显示。

    方法:
        add: 默认后端用来登记页面；页面由外部管理器注册时可以不支持。
        show: 显示某一页并返回它。
        default_key: 不指定 key 时显示哪一页。
    """

    def add(self, key: Hashable, page: Any) -> None:
        """登记页面（控件或返回控件的工厂）。"""

    def show(self, key: Hashable) -> tk.Misc:
        """显示并返回页面控件。"""

    def default_key(self) -> Optional[Hashable]:
        """默认要显示的页面 key；没有页面时返回 ``None``。"""


class PackBackend:
    """默认后端：页面用 ``pack`` 叠在同一个容器里，切页 ``pack_forget``。

    参数:
        host: 承载页面的容器。
        fill / expand: 显示页面时传给 ``pack`` 的参数。
    """

    def __init__(self, host: tk.Misc, fill: str = "both", expand: bool = True) -> None:
        self._host = host
        self._fill = fill
        self._expand = bool(expand)
        #: key -> 控件或「返回控件」的工厂
        self._specs: dict[Hashable, Any] = {}
        #: 已经真正创建出来的页面
        self._pages: dict[Hashable, tk.Misc] = {}
        self._current: Optional[Hashable] = None

    def add(self, key: Hashable, page: Any) -> None:
        self._specs[key] = page

    def default_key(self) -> Optional[Hashable]:
        return next(iter(self._specs), None)

    def ensure(self, key: Hashable) -> tk.Misc:
        """取页面，没建就建；调用方要保证 key 已登记。"""
        page = self._pages.get(key)
        if page is None:
            spec = self._specs[key]
            page = spec if isinstance(spec, tk.Misc) else spec()
            self._pages[key] = page
        return page

    def show(self, key: Hashable) -> tk.Misc:
        page = self.ensure(key)
        if self._current == key and page.winfo_ismapped():
            return page
        for other in self._pages.values():
            if other is not page:
                other.pack_forget()
        page.pack(fill=self._fill, expand=self._expand)
        self._current = key
        return page


class PageSwitcher:
    """管理「key → 页面」的切换，并跟随任意读得出当前值的来源控件。

    参数:
        host: 承载页面的容器；用默认后端时必填。
        fill / expand: 默认后端显示页面时传给 ``pack`` 的参数。
        on_switch: 每次换页后调用 ``(key, page)``，可用于复位滚动、懒加载。
        backend: 自定义页面后端；传了就不再使用 ``host`` / ``fill`` / ``expand``。

    用法::

        switcher = PageSwitcher(body)
        switcher.add("概览", lambda: OverviewPage(body))   # 惰性创建
        switcher.add("设置", SettingsPage(body))           # 现成控件
        switcher.bind(nav).bind(segmented).bind(dropdown)
        switcher.show("概览")
    """

    def __init__(
        self,
        host: Optional[tk.Misc] = None,
        *,
        fill: str = "both",
        expand: bool = True,
        on_switch: SwitchHook = None,
        backend: Optional[PageBackend] = None,
    ) -> None:
        """建切换器；此时还不创建任何页面。"""
        if backend is None:
            if host is None:
                raise TypeError("PageSwitcher 需要 host 或 backend 之一")
            backend = PackBackend(host, fill, expand)
        self._backend = backend
        self._on_switch = on_switch
        #: 来源控件与它的取值函数
        self._sources: list[tuple[Any, Reader]] = []
        self._current: Optional[Hashable] = None

    # ---- 注册 ----
    def add(self, key: Hashable, page: Any) -> "PageSwitcher":
        """注册一页（默认后端专用）。

        参数:
            key: 页面标识，来源控件读出来的值要和它一致。
            page: 页面控件；也可以传无参函数，第一次切到这一页时才创建。
        """
        self._backend.add(key, page)
        return self

    def add_all(self, pages: dict[Hashable, Any]) -> "PageSwitcher":
        """批量注册，等价于对每一项调用 :meth:`add`。"""
        for key, page in pages.items():
            self.add(key, page)
        return self

    # ---- 切换 ----
    def show(self, key: Optional[Hashable] = None) -> tk.Misc:
        """显示 ``key`` 对应的页面；不传时显示第一页。

        默认后端会把其他页面只 ``pack_forget``，不销毁，输入内容和滚动位置都保留。
        """
        if key is None:
            key = self._backend.default_key()
            if key is None:
                raise ValueError("PageSwitcher 还没有注册任何页面")

        page = self._backend.show(key)
        if self._current == key:
            return page
        # 先记下当前页，再同步来源控件：set() 可能触发来源的 command，
        # 回到 show() 时会被上面的「同一页」判断挡住，不会递归。
        self._current = key
        self._sync_sources(key)
        if self._on_switch is not None:
            self._on_switch(key, page)
        return page

    @property
    def current(self) -> Optional[Hashable]:
        """当前显示的页面 key；还没显示过时为 ``None``。"""
        return self._current

    # ---- 绑定来源 ----
    def bind(self, source: Any, *, read: Reader = None) -> "PageSwitcher":
        """让来源控件切换页面。

        参数:
            source: 任意能读当前值的控件；常见的有 ``SideGroup``、
                ``Segmented``、``DropField``。
            read: 自定义取值函数，参数是来源控件；默认先试 ``get()``，
                再试 ``get_label()``。

        注意：会接管来源控件已有的 ``command`` 回调。
        """
        reader = read or _read_value
        handler = lambda *_args, _r=reader, _s=source: self.show(_r(_s))  # noqa: E731
        # kit 的控件都把回调存在 _command 里（有的只允许构造时传），
        # 直接替换即可；普通 CTk 按钮同样读这个属性。
        if hasattr(source, "_command"):
            source._command = handler
        else:
            source.configure(command=handler)
        self._sources.append((source, reader))
        return self

    def _sync_sources(self, key: Hashable) -> None:
        """把当前 key 写回来源控件，导航高亮才和页面一致。"""
        for source, _reader in self._sources:
            setter = getattr(source, "set", None)
            if callable(setter):
                with contextlib.suppress(Exception):
                    setter(key)


def _read_value(source: Any) -> Hashable:
    """默认取值：优先 ``get()``，没有再试 ``get_label()``。"""
    getter = getattr(source, "get", None)
    if callable(getter):
        with contextlib.suppress(Exception):
            return getter()
    label = getattr(source, "get_label", None)
    if callable(label):
        return label()
    raise TypeError(f"{type(source).__name__} 读不出当前值，请给 bind(read=...)")
