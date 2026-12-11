"""按钮组切换：每页内容不同（按钮 / 输入框 / 开关），统一交给 PageSwitcher。"""

import ctk_kit as ctk

app = ctk.App(title="按钮组切换", size=(560, 320))

names = ["按钮页", "输入页", "开关页"]

nav = ctk.SideGroup(app, names, value="按钮页")
nav.pack(side="left", padx=16, pady=16, anchor="n")

body = ctk.Frame(app, fg_color="transparent")
body.pack(side="left", fill="both", expand=True, padx=(0, 16), pady=16)


def button_page():
    """按钮页：一个主按钮。"""
    page = ctk.Frame(body, fg_color="transparent")
    ctk.PrimaryButton(page, "点我").pack(anchor="w", pady=8)
    return page


def entry_page():
    """输入页：一个输入框。"""
    page = ctk.Frame(body, fg_color="transparent")
    ctk.CTkEntry(page, placeholder_text="输入点什么").pack(fill="x", pady=8)
    return page


def switch_page():
    """开关页：一个开关。"""
    page = ctk.Frame(body, fg_color="transparent")
    ctk.Switch(page, text="启用通知", value=True).pack(anchor="w", pady=8)
    return page


# 传函数而不是现成控件：第一次切到这一页时才创建
pages = ctk.PageSwitcher(body)
pages.add("按钮页", button_page)
pages.add("输入页", entry_page)
pages.add("开关页", switch_page)

pages.bind(nav)
pages.show("按钮页")

app.mainloop()
