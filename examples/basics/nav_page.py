"""导航页：标签页、侧边导航这类「切换页面显示」的组件。

页面统一拆成「UI 类 + 事件类」，事件类在构造时自动 bind_events()。
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from ctk_kit import (
    Card,
    CTkLabel,
    DropField,
    Frame,
    HintLabel,
    PageBase,
    PageHeader,
    PageSwitcher,
    Scrollable,
    Segmented,
    SidebarNav,
    SideGroup,
    SideGroupBar,
    Tabs,
)
from code_block import code_button

#: 标签页的标签与说明。
TAB_PAGES = {
    "常规": "常用设置放在这一页：主题、字号、语言。",
    "高级": "低频选项收进这里：缓存、代理、实验特性。",
    "关于": "ctk-kit · 标签页只是容器，内容由你自己放。",
}

#: 侧边导航的页面名与（标题, 说明）。
NAV_PAGES = {
    "概览": ("工作台", "今天有 3 个任务、2 条消息。"),
    "数据": ("数据面板", "这里放图表和统计。"),
    "设置": ("设置", "账号、通知与外观。"),
}

#: 按钮组侧边栏的项：最外层都是可展开分组，展开后是一个按钮组。
BAR_ITEMS = [
    ("导航", [("概览", "navigation"), ("数据", "list")], "navigation"),
    ("设置", [("常规", "setting"), ("高级", "filter")], "setting"),
]

#: 按钮组侧边栏接的四页：分组里的子项也是独立页面。
BAR_PAGES = {
    "概览": ("工作台", "最外层都是分组，展开后直接是按钮组。"),
    "数据": ("数据面板", "同一组里的按钮互斥选中。"),
    "常规": ("常规设置", "换一个分组，上一组的高亮会自动清掉。"),
    "高级": ("高级设置", "切换页面时分组会自动展开并高亮。"),
}


def _page_panel(master: tk.Misc, title: str, text: str) -> tk.Misc:
    """侧边导航里的一页：标题 + 一句说明。"""
    panel = Frame(master, fg_color="transparent")
    CTkLabel(panel, text=title, anchor="w").pack(anchor="w", padx=10, pady=(14, 4))
    HintLabel(panel, text).pack(anchor="w", padx=10)
    return panel


def _nav_builder(title: str, text: str) -> Callable[[tk.Misc], tk.Misc]:
    """生成 SidebarNav 需要的建页函数。"""
    return lambda master: _page_panel(master, title, text)


class NavPageUI(PageBase):
    """导航页 UI：只建控件，事件留给 NavPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "导航")
        self.header.info.configure(text="标签页 / 按钮组 / 侧边导航 / 按钮组侧边栏")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "切换标签页、按钮组或侧边导航，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_tabs,
                self._build_group,
                self._build_group_horizontal,
                self._build_switcher,
                self._build_sidebar,
                self._build_group_bar,
            ],
        )

    def _build_tabs(self, area: tk.Misc) -> None:
        """标签页：三个标签各自一块内容，切换只换内容不重建窗口。"""
        box = Card(area, inside_title="标签页（Tabs）")
        box.pack(fill="x", pady=15)

        self.tabs = Tabs(box, values=list(TAB_PAGES), height=190, border_width=0)
        self.tabs.pack(fill="x", padx=16, pady=(14, 14))
        for name, text in TAB_PAGES.items():
            CTkLabel(self.tabs.tab(name), text=text, anchor="w", justify="left").pack(
                anchor="w", padx=16, pady=20
            )

        self.tab_hint = HintLabel(box, "当前：常规")
        self.tab_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# Tabs 封装 CTkTabview：底色、描边、选中色和分段控件一致。\n"
            "# 每个标签自带内容区，切换标签只是显示另一块，不会重建。\n"
            "\n"
            'tabs = Tabs(box, values=["常规", "高级", "关于"], command=on_tab)\n'
            'tabs.pack(fill="both", expand=True)\n'
            'CTkLabel(tabs.tab("常规"), text="常用设置").pack()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_group(self, area: tk.Misc) -> None:
        """按钮组（竖排）：左侧按钮切换右侧内容，适合设置类二级导航。"""
        box = Card(area, inside_title="按钮组·竖排（SideGroup）")
        box.pack(fill="x", pady=15)

        holder = Frame(box, fg_color="transparent", height=210)
        holder.pack(fill="x", padx=16, pady=(14, 8))
        holder.pack_propagate(False)

        self.group_nav = SideGroup(
            holder,
            list(NAV_PAGES),
            value="概览",
            images=["navigation", "list", "setting"],
            command=self._on_group_nav,
        )
        self.group_nav.pack(side="left",)

        body = Frame(holder, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=(16, 0))

        # 三页都建好，切换时只做 pack / pack_forget，不重建控件
        self.group_pages = {
            name: _page_panel(body, title, text)
            for name, (title, text) in NAV_PAGES.items()
        }
        self.group_pages["概览"].pack(fill="both", expand=True)

        self.group_hint = HintLabel(box, "当前页：概览")
        self.group_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# SideGroup 只负责选中；分页在回调里换页。\n"
            "# 竖排适合设置页这类二级导航，选项多也好扫。\n"
            "# images 传图标名列表，长度必须和 values 一致，图标在文字左边。\n"
            "\n"
            "pages = {name: build_page(body, name) for name in PAGES}\n"
            'pages["概览"].pack(fill="both", expand=True)\n'
            "\n"
            "def on_pick(widget):\n"
            "    for name, page in pages.items():\n"
            "        if name == widget.get_label():\n"
            '            page.pack(fill="both", expand=True)\n'
            "        else:\n"
            "            page.pack_forget()\n"
            "\n"
            'nav = SideGroup(holder, ["概览", "数据", "设置"],\n'
            '                images=["navigation", "list", "setting"],\n'
            '                value="概览", command=on_pick)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 按钮组：command 只能构造时传，事件类覆写 ----
    def _on_group_nav(self, widget: SideGroup) -> None:
        """按钮组切页：UI 类空实现，由事件类覆写。"""

    def _build_group_horizontal(self, area: tk.Misc) -> None:
        """按钮组（横排）：顶部按钮切换下方内容，适合内容区的视图切换。"""
        box = Card(area, inside_title="按钮组·横排（SideGroup）")
        box.pack(fill="x", pady=15)

        self.h_group = SideGroup(
            box,
            list(NAV_PAGES),
            orientation="horizontal",
            value="概览",
            images=["navigation", "list", "setting"],
            command=self._on_group_horizontal,
        )
        self.h_group.pack(anchor="w", padx=16, pady=(14, 10))

        self.h_group_body = Frame(box, fg_color="transparent")
        self.h_group_body.pack(fill="both", expand=True, padx=16, pady=(0, 10))

        self.h_group_pages = {
            name: _page_panel(self.h_group_body, title, text)
            for name, (title, text) in NAV_PAGES.items()
        }
        self.h_group_pages["概览"].pack(fill="both", expand=True)

        self.h_group_hint = HintLabel(box, "当前页：概览")
        self.h_group_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 横排：细条在文字下方、文字居中，紧贴内容区。\n"
            "# 分页写法与竖排一致，只改 orientation。\n"
            "# images 同样是图标名列表，长度必须和 values 一致。\n"
            "\n"
            "pages = {name: build_page(body, name) for name in PAGES}\n"
            'pages["概览"].pack(fill="both", expand=True)\n'
            "\n"
            "def on_pick(widget):\n"
            "    for name, page in pages.items():\n"
            "        if name == widget.get_label():\n"
            '            page.pack(fill="both", expand=True)\n'
            "        else:\n"
            "            page.pack_forget()\n"
            "\n"
            'nav = SideGroup(box, ["概览", "数据", "设置"],\n'
            '                orientation="horizontal",\n'
            '                images=["navigation", "list", "setting"],\n'
            '                value="概览", command=on_pick)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _on_group_horizontal(self, widget: SideGroup) -> None:
        """横排按钮组切页：UI 类空实现，由事件类覆写。"""

    def _build_switcher(self, area: tk.Misc) -> None:
        """页面切换器：按钮组 / 分段 / 下拉共用同一组页面。"""
        box = Card(area, inside_title="页面切换器（PageSwitcher）")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.switch_seg = Segmented(row, list(NAV_PAGES), width=240)
        self.switch_seg.pack(side="left")
        self.switch_drop = DropField(row, values=list(NAV_PAGES), width=160)
        self.switch_drop.pack(side="left", padx=(12, 0))

        holder = Frame(box, fg_color="transparent", height=210)
        holder.pack(fill="x", padx=16, pady=(0, 8))
        holder.pack_propagate(False)

        self.switch_nav = SideGroup(
            holder,
            list(NAV_PAGES),
            value="概览",
            images=["navigation", "list", "setting"],
        )
        self.switch_nav.pack(side="left")

        body = Frame(holder, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=(16, 0))

        # 页面按需创建：第一次切到某一页才建，启动更快
        self.switcher = PageSwitcher(body, on_switch=self._on_switch_page)
        for name, (title, text) in NAV_PAGES.items():
            self.switcher.add(
                name,
                lambda t=title, x=text: _page_panel(body, t, x),
            )

        self.switch_hint = HintLabel(box, "当前页：概览")
        self.switch_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 一个切换器可以接任意多种来源，来源之间会自动同步。\n"
            "\n"
            "switcher = PageSwitcher(body, on_switch=on_change)\n"
            "for name, build in PAGES.items():\n"
            "    switcher.add(name, lambda n=name: build(body))\n"
            "\n"
            "switcher.bind(nav)        # SideGroup\n"
            "switcher.bind(segmented)  # Segmented\n"
            "switcher.bind(dropdown)   # DropField\n"
            '\n'
            'switcher.show("概览")     # 代码切页，来源控件同步高亮',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _on_switch_page(self, key, page) -> None:
        """切换器换页：UI 类空实现，由事件类覆写。"""

    def _build_sidebar(self, area: tk.Misc) -> None:
        """侧边导航：左侧按钮切右页，页面按需创建。"""
        box = Card(area, inside_title="侧边导航（SidebarNav）")
        box.pack(fill="x", pady=15)

        holder = Frame(box, fg_color="transparent", height=280)
        holder.pack(fill="x", padx=16, pady=(14, 8))
        holder.pack_propagate(False)

        self.demo_nav = SidebarNav(
            holder,
            title="工作台",
            subtitle="切换页面内容",
            logo=False,
            width=140,
            padding=(14, 14),
            pages={
                name: _nav_builder(title, text)
                for name, (title, text) in NAV_PAGES.items()
            },
            initial="概览",
            on_change=self._on_nav_change,
        )
        self.demo_nav.pack(fill="both", expand=True)

        self.nav_hint = HintLabel(box, "当前页：概览")
        self.nav_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# SidebarNav = 侧边按钮 + 页面容器，点击只创建目标页。\n"
            "# 桌面应用的主框架可以直接用它，示例里单独嵌一块演示。\n"
            "\n"
            "nav = SidebarNav(\n"
            '    root, title="工作台",\n'
            '    pages={"概览": build_overview, "设置": build_settings},\n'
            ")\n"
            "nav.show(\"设置\")   # 代码切页，按钮会一起高亮",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_group_bar(self, area: tk.Misc) -> None:
        """按钮组侧边栏：普通按钮 + 可展开分组，直接接页面切换器。"""
        box = Card(area, inside_title="按钮组侧边栏（SideGroupBar）")
        box.pack(fill="x", pady=15)

        holder = Frame(box, fg_color="transparent", height=250)
        holder.pack(fill="x", padx=16, pady=(14, 8))
        holder.pack_propagate(False)

        self.bar_nav = SideGroupBar(holder, BAR_ITEMS, value="概览")
        self.bar_nav.pack(side="left", anchor="n")

        body = Frame(holder, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=(16, 0))

        self.bar_switcher = PageSwitcher(body, on_switch=self._on_bar_switch)
        for name, (title, text) in BAR_PAGES.items():
            self.bar_switcher.add(
                name,
                lambda t=title, x=text: _page_panel(body, t, x),
            )

        self.bar_hint = HintLabel(box, "当前页：概览")
        self.bar_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 最外层每一项都是分组：(\"组名\", [子项...], \"可选图标\")。\n"
            "# 展开后里面直接是 SideGroup，子项写法完全一样。\n"
            "\n"
            "bar = SideGroupBar(holder, [\n"
            '    ("导航", [("概览", "navigation"), ("数据", "list")], "navigation"),\n'
            '    ("设置", [("常规", "setting"), ("高级", "filter")], "setting"),\n'
            '], value="概览")\n'
            "\n"
            "switcher = PageSwitcher(body)\n"
            "switcher.add_all(PAGES)\n"
            "switcher.bind(bar)        # 点按钮换页；set() 会自动展开分组\n"
            'switcher.show("概览")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _on_bar_switch(self, key, page) -> None:
        """按钮组侧边栏换页：UI 类空实现，由事件类覆写。"""


class NavPage(NavPageUI):
    """事件类：等卡片建完再自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """挂标签页切换与页面切换器的来源控件。"""
        self.tabs.configure(command=self._on_tab)
        # 三种来源接到同一个切换器；show() 时会把选中态同步给另外两个
        self.switcher.bind(self.switch_nav).bind(self.switch_seg).bind(self.switch_drop)
        self.switcher.show("概览")
        # 按钮组侧边栏：自己带 get()/set()，bind 后点击即换页
        self.bar_switcher.bind(self.bar_nav)
        self.bar_switcher.show("概览")

    def _on_tab(self, name: str) -> None:
        """切换标签页。"""
        self.tab_hint.configure(text=f"当前：{name}")
        self.feedback.configure(text=f"标签页切到「{name}」，内容区跟着显示")

    def _on_group_nav(self, widget: SideGroup) -> None:
        """竖排按钮组切页：只显示目标页，其他页收起。"""
        name = widget.get_label()
        for page_name, page in self.group_pages.items():
            if page_name == name:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
        self.group_hint.configure(text=f"当前页：{name}")
        self.feedback.configure(text=f"竖排按钮组切到「{name}」页")

    def _on_group_horizontal(self, widget: SideGroup) -> None:
        """横排按钮组切页：只显示目标页，其他页收起。"""
        name = widget.get_label()
        for page_name, page in self.h_group_pages.items():
            if page_name == name:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
        self.h_group_hint.configure(text=f"当前页：{name}")
        self.feedback.configure(text=f"横排按钮组切到「{name}」页")

    def _on_switch_page(self, key, page) -> None:
        """页面切换器换页：三套来源共用，只更新回显。"""
        self.switch_hint.configure(text=f"当前页：{key}")
        self.feedback.configure(text=f"页面切换器切到「{key}」页")

    def _on_nav_change(self, name: str) -> None:
        """侧边导航切页；``SidebarNav`` 构造时就会回调一次。"""
        hint = getattr(self, "nav_hint", None)
        if hint is not None:
            hint.configure(text=f"当前页：{name}")
        self.feedback.configure(text=f"侧边导航切到「{name}」页，页面按需创建")

    def _on_bar_switch(self, key, page) -> None:
        """按钮组侧边栏换页：更新提示与底部回显。"""
        self.bar_hint.configure(text=f"当前页：{key}")
        self.feedback.configure(text=f"按钮组侧边栏切到「{key}」页")
