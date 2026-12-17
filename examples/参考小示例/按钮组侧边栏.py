"""按钮组侧边栏：分组展开 + 右侧页面切换，可直接运行。

最外层每一项都是可展开分组，展开后是 SideGroup 按钮组；子项通过
PageSwitcher.bind(bar) 自动切换右侧页面。
"""

import tkinter as tk

import ctk_kit as ctk

app = ctk.App(title="按钮组侧边栏", size=(880, 560))

#: 分组项：("组名", [子项...], "可选图标")；只支持两层。
ITEMS = [
    ("导航", [("概览", "navigation"), ("数据面板", "list")], "navigation"),
    ("外观", [("主题", "setting"), ("字体", "file")], "setting"),
    ("关于", [("版本信息", "info")], "info"),
]

#: 子项 → 页面标题与说明；key 和子项文字一致。
PAGES = {
    "概览": ("概览", "最外层都是可展开分组，点组名展开 / 收起。"),
    "数据面板": ("数据面板", "同一分组里的子项互斥选中，只保留一个高亮。"),
    "主题": ("主题设置", "切换窗口主题，侧栏底色跟随当前主题。"),
    "字体": ("字体设置", "页面切换由 PageSwitcher.bind(bar) 接管。"),
    "版本信息": ("版本信息", "这是 ctk-kit 按钮组侧边栏的独立小示例。"),
}

#: 主题名 → App.set_theme 的参数。
THEMES = {"云母": "mica", "霜雾": "frosted", "深空": "dark", "亚克力": "acrylic"}

shell = ctk.Frame(app, fg_color="transparent")
shell.pack(fill="both", expand=True, padx=(0,18), pady=18)

sidebar = ctk.Frame(
    shell,
    fg_color=ctk.tokens.COLOR_SIDE,
    corner_radius=ctk.tokens.RADIUS_MEDIUM,
    width=210,
)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

# 背景默认透明、跟随父容器；也可以直接传 fg_color=ctk.tokens.COLOR_SIDE，
# 或运行时用 bar.set_background(...) 切换。
bar = ctk.SideGroupBar(sidebar, ITEMS, value="概览", width=176)
bar.pack(fill="x", padx=14, pady=14)


def build_page(page: tk.Misc, title: str, text: str) -> tk.Misc:
    """一页内容：标题 + 一句说明。"""
    box = ctk.Frame(page, fg_color="transparent")
    ctk.CTkLabel(box, text=title, anchor="w").pack(fill="x", pady=(6, 8))
    ctk.HintLabel(box, text).pack(fill="x")
    return box


body = ctk.Frame(shell, fg_color="transparent")
body.pack(side="left", fill="both", expand=True, padx=(18, 0))


def build_theme_page() -> tk.Misc:
    """主题页：切换窗口主题，侧栏背景跟着当前主题走。"""
    box = ctk.Frame(body, fg_color="transparent")
    ctk.CTkLabel(box, text="主题设置", anchor="w").pack(fill="x", pady=(6, 8))
    hint = ctk.HintLabel(box, "当前主题：云母")
    hint.pack(fill="x", pady=(0, 12))

    row = ctk.Row(box)
    row.pack(fill="x")
    ctk.FieldLabel(row, "主题").pack(side="left", anchor="nw")

    def switch(widget) -> None:
        """换主题：整窗重绘后把侧栏底色按新主题再刷一次。"""
        name = widget.get()
        app.set_theme(THEMES[name])
        sidebar.configure(fg_color=ctk.tokens.COLOR_SIDE)
        bar.apply_theme()
        hint.set_text(f"当前主题：{name}")

    ctk.Segmented(
        row, list(THEMES), command=switch, width=360
    ).pack(side="left", padx=(8, 0))
    return box


#: 需要特殊内容的页面；其余页面走通用标题 + 说明。
PAGE_BUILDERS = {"主题": build_theme_page}

switcher = ctk.PageSwitcher(body)
for key, (title, text) in PAGES.items():
    builder = PAGE_BUILDERS.get(key)
    if builder is not None:
        switcher.add(key, builder)
    else:
        switcher.add(key, lambda t=title, x=text: build_page(body, t, x))

switcher.bind(bar)
switcher.show("概览")

if __name__ == "__main__":
    app.mainloop()
