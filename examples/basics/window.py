"""最小窗口示例：侧边栏 + 各组件页，全部只用 ctk_kit。

页面统一拆成「UI 类 + 事件类」，事件类在构造时自动 bind_events()。
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
from pathlib import Path

from ctk_kit import ctk
from PIL import Image

from ctk_kit import (
    __version__ as _ctk_version,
    App, HotApp,
    Avatar,
    CTkButton,
    CTkImage,
    Frame,
    Label,
    tokens as T,
)
from ctk_kit.fonts import get_font

from group_nav import GroupedNav

from button_page import ButtonPage
from choices_page import ChoicesPage
from font_page import FontPage
from collapse_page import CollapsePage
from datetime_page import TimeDatePage
from dialog_page import DialogPage
from extras_page import ExtrasPage
from image_page import ImagePage
from inputs_page import InputsPage
from listing_page import ListingPage
from menu_page import MenuPage
from misc_page import MiscPage
from nav_page import NavPage
from notify_page import NotifyPage
from overview_page import OverviewPage
from profile_page import ProfilePage
from progress_page import ProgressPage
from select_page import SelectPage
from settings_page import SettingsPage
from table_page import TablePage
from theme_page import ThemePage
from window_state import WindowStateStore

_ICON_DIR = Path(__file__).resolve().parents[2] / "ctk_kit" / "Icon"

#: 侧边栏可见的页面：显示名 → 页面类。启动器（launcher.py）也复用这份清单。
PAGES: dict[str, type] = {
    "总览": OverviewPage,
    "按钮": ButtonPage, "输入": InputsPage, "下拉": SelectPage, "选择切换": ChoicesPage, "表格": TablePage,
    "导航": NavPage,
    "提示": NotifyPage,
    "对话框": DialogPage,
    "菜单": MenuPage,
    "时间日期": TimeDatePage,
    "滑动与进度条": ProgressPage,
    "展开": CollapsePage,

    "图片": ImagePage,
    "列表": ListingPage,
    "组件": ExtrasPage,
    "杂项": MiscPage,
    "字体": FontPage,
    "全局": ThemePage,
}

#: 侧边栏隐藏的页面（头像 / 齿轮进入），启动器里同样列出来。
HIDDEN_PAGES: dict[str, type] = {
    "个人中心": ProfilePage,
    "设置": SettingsPage,
}

#: 自动分组：组名 → (组图标, 组内页面)；没列到的页面兜底进「其他」。
NAV_GROUPS = [
    ("入门", "star", ["总览"]),
    ("基础控件", "menu", ["按钮", "输入", "下拉", "选择切换"]),
    ("数据展示", "list", ["表格", "列表", "图片"]),
    ("反馈与弹层", "alert", ["提示", "对话框", "菜单"]),
    ("交互与动画", "loading", ["滑动与进度条", "展开"]),
    ("时间与导航", "clock", ["时间日期", "导航"]),
    ("高级功能", "setting", ["组件", "杂项", "字体", "全局"]),
]

#: 每个页面最合适的图标；找不到对应图标时用 DEFAULT_PAGE_ICON。
PAGE_ICONS = {
    "总览": "star",
    "按钮": "plus",
    "输入": "edit",
    "下拉": "chevron-down",
    "选择切换": "check",
    "表格": "list",
    "列表": "menu",
    "图片": "image",
    "提示": "info",
    "对话框": "alert",
    "菜单": "menu",
    "时间日期": "clock",
    "滑动与进度条": "loading",
    "展开": "chevron-down",
    "导航": "navigation",
    "组件": "more-horizontal",
    "杂项": "question",
    "字体": "file",
    "全局": "setting",
}

DEFAULT_PAGE_ICON = "file"


def nav_items() -> list[tuple[str, list[tuple[str, str]], str]]:
    """按 NAV_GROUPS 生成按钮组侧边栏的项；漏掉的页面收进「其他」。"""
    items: list[tuple[str, list[tuple[str, str]], str]] = []
    used: set[str] = set()
    for group, icon, names in NAV_GROUPS:
        children = [
            (name, PAGE_ICONS.get(name, DEFAULT_PAGE_ICON))
            for name in names
            if name in PAGES
        ]
        if children:
            items.append((group, children, icon))
            used.update(name for name, _icon in children)
    leftover = [name for name in PAGES if name not in used]
    if leftover:
        items.append(
            (
                "其他",
                [(name, PAGE_ICONS.get(name, DEFAULT_PAGE_ICON)) for name in leftover],
                "more-horizontal",
            )
        )
    return items


def _tinted_icon(name: str, color: str) -> Image.Image:
    """把单色图标按 alpha 通道换成指定颜色，保留透明边缘。

    只备一版深色稿即可，深色主题下换成浅色，不必另下浅色图。
    """
    image = Image.open(_ICON_DIR / name).convert("RGBA")
    solid = Image.new("RGBA", image.size, color)
    solid.putalpha(image.getchannel("A"))
    return solid


def build_shell(app: "DemoApp") -> None:
    """建整个界面外壳（侧栏 + 页面容器），冷启动和热模式重建共用。"""
    previous = getattr(app, "nav", None)
    if previous is not None:
        try:
            app._themeables.remove(previous)
        except (AttributeError, ValueError):
            pass
        try:
            previous.destroy()
        except Exception:  # noqa: BLE001 - 上一版可能已被清空
            pass

    # 启动器用 CTK_DEMO_INITIAL 指定首屏，写错回落到「总览」。
    initial = os.environ.get("CTK_DEMO_INITIAL") or "总览"
    if initial not in PAGES and initial not in HIDDEN_PAGES:
        initial = "总览"

    # 页面类本身就是构建器：按钮组侧边栏只要可调用对象。
    app.nav = GroupedNav(
        app,
        title="ctk-kit",
        subtitle=f"v{_ctk_version} · 示例",
        items=nav_items(),
        pages={**PAGES, **HIDDEN_PAGES},
        footer=app._build_account,
        width=200,  # 侧栏固定宽度（逻辑像素），窗口拉宽时不跟着变
        initial=initial,
        gap=6,
    )
    app.nav.pack(fill="both", expand=True)
    # 外观 / 配色切换时，让侧栏外壳和分组按钮一起重刷
    app.register_themeable(app.nav)


class DemoApp(App):
    def __init__(self) -> None:
        # 持久化交给使用方：示例自己接 ~/.ctk-kit/window.json，不传则不记。
        state = WindowStateStore()
        super().__init__(
            title="ctk-kit 组件总栏",
            size=(1200, 800),
            min_size=(380, 220),
            center=True,
            state=state,
        )
        # 设置页要回写底色 / 透明度，先把 store 挂给它。
        self.state_store = state
        build_shell(self)

    def _restore_frost(self) -> None:
        """恢复持久化的背景窗口设置；没记录或不是毛玻璃就跳过。"""
        store = getattr(self, "state_store", None)
        record = store.read_frost() if store is not None else None
        if not record or not getattr(self, "frost_active", False):
            return
        self.set_frost_backdrop(
            record["color"],
            alpha=record["alpha"],
            spread=record["spread"],
        )

    def set_backdrop(self, mode, *, save: bool = True):
        """切到毛玻璃后，把上次存的底色盖回自动创建的那一层。"""
        super().set_backdrop(mode, save=save)
        self.after(120, self._restore_frost)

    def _build_account(self, parent: tk.Misc) -> None:
        """侧边栏底部一行：左边头像 + 名字进个人中心，右边齿轮进设置。"""
        row = Frame(parent)
        row.pack(fill="x", pady=(0, 8))

        Avatar(
            row,
            text="加点盐",
            size=32,
            status="online",
            command=self._open_profile,
        ).pack(side="left")

        name = Label(
            row,
            text="加点盐",
            font=get_font((T.FONT_NAME, 13, "bold")),
            anchor="w",
            cursor="hand2",
        )
        name.pack(side="left", fill="x", expand=True, padx=(8, 0))
        name.on_click(lambda _event: self._open_profile())

        # 齿轮靠右，与头像同行；只放深色稿，深色主题按 alpha 换浅色。
        self._gear = CTkImage(
            light_image=_tinted_icon("setting.png", "#3a3f47"),
            dark_image=_tinted_icon("setting.png", "#c9cfd8"),
            size=(17, 17),
        )
        self.settings_button = CTkButton(
            row,
            text="",
            image=self._gear,
            width=30,
            height=28,
            fg_color="transparent",
            hover_color=T.COLOR_SOFT_HOVER,
            corner_radius=T.RADIUS_SMALL,
            command=self._open_settings,
        )
        self.settings_button.pack(side="right", padx=(6, 0))

    def _open_profile(self) -> None:
        """切到个人中心页。"""
        self.nav.show("个人中心")

    def _open_settings(self) -> None:
        """切到设置页。"""
        self.nav.show("设置")


class _StandaloneNav:
    """单页模式下的 ``app.nav`` 占位：页面里的跳转直接忽略，不报错。"""

    def show(self, _name: str) -> None:
        """单页模式没有其它页面可切。"""


def run_single_page(name: str) -> None:
    """只显示一页：不建侧边栏，也不建其它页面。

    参数:
        name: 页面名，见 PAGES / HIDDEN_PAGES。
    """
    page_class = PAGES.get(name) or HIDDEN_PAGES.get(name)
    if page_class is None:
        available = "、".join([*PAGES, *HIDDEN_PAGES])
        raise SystemExit(f"未知页面：{name}（可用：{available}）")
    app = App(
        title=f"ctk-kit · {name}",
        size=(1200, 800),
        min_size=(380, 220),
        center=True,
    )
    # 个人中心等页面会拿 app.nav 跳转，单页模式给个空实现
    app.nav = _StandaloneNav()
    page = page_class(app)
    page.pack(fill="both", expand=True)
    app.mainloop()


def main() -> None:
    """默认打开完整示例；带页面名参数时只打开那一页。"""
    names = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    if names:
        run_single_page(names[0])
        return
    DemoApp().mainloop()


if __name__ == "__main__":
    main()
elif __name__ == "hot_scene":
    # HotApp 重跑场景时窗口已存在：按当前代码重建整个外壳（页面状态重置）
    if HotApp._live is not None:
        build_shell(HotApp._live)
