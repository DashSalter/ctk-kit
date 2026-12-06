import ctk_kit as ctk

"""主题切换：用 Segmented / DropField 切换 App 外观主题。"""


def on_theme(value: str) -> None:
    app.set_theme(value)  # 只换主题，颜色用主题默认值


app = ctk.App(title="主题切换", size=(460, 140))

# 回调收到的是控件，用 get() 取当前主题名
ctk.Segmented(
    app,
    ["Mica", "Frosted", "Dark", "Acrylic"],
    width=380,
    command=lambda widget: on_theme(widget.get()),
).pack()

ctk.DropField(
    app,
    values=["Mica", "Frosted", "Dark", "Acrylic"],
    command=on_theme,
    placeholder="点右侧箭头选择主题",
    width=380,
).pack()

app.mainloop()
