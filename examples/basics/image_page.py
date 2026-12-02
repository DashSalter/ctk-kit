"""图片页：显示图片、滚轮缩放、按住左键拖动看局部、双击复位。

和 ``table_page.py`` 一样拆成「UI 类 + 事件类」：``ImagePageUI`` 只建控件，
``ImagePage`` 在构造时自动 ``bind_events()``，缩放回调也统一在事件类里接上。
示例图片是现场用 Pillow 画的，仓库里不放素材文件。
两张卡片的调用示例收在卡片右上角的「查看实现」弹窗里，点开就能复制。
"""

from __future__ import annotations

import tkinter as tk
from functools import lru_cache

import customtkinter as ctk

from ctk_kit import (
    Card,
    FieldLabel,
    HintLabel,
    ImageViewer,
    PageBase,
    PageHeader,
    Row,
    Scrollable,
    SearchBox,
    SecondaryButton,
    Segmented,
    TextArea,
    icon,
    icon_names,
    tokens as T,
)
from code_block import code_button

#: 演示图的尺寸：放大后要看得出细节，缩小后又能完整放进窗口。
DEMO_SIZE = (1200, 800)

#: 图标网格的列数 / 图标边长。
ICON_COLUMNS = 8
ICON_SIZE = 24

#: 图标演示用的双色（浅色主题 / 深色主题）。
SAMPLE_COLOR = "#3a3f47"
SAMPLE_DARK_COLOR = "#d5dae1"

#: 主题分段：显示名 → ``App.set_theme`` 的参数值。
THEME_NAMES = {"Mica": "mica", "毛玻璃": "frosted", "深空": "dark", "亚克力": "acrylic"}

#: 分段上显示的名字，顺序与 THEME_NAMES 一致。
THEMES = tuple(THEME_NAMES)

#: 内置图标名，UI 类建网格时要用。
ICON_NAMES = icon_names()


@lru_cache(maxsize=4)
def _demo_image(variant: int = 1):
    """现场画一张细节够多的示意图，放大后能看出清晰度的变化。

    不往仓库里塞图片文件，示例页也能独立跑。
    """
    from PIL import Image, ImageDraw, ImageFont

    width, height = DEMO_SIZE
    image = Image.new("RGB", (width, height), (16, 22, 38))
    draw = ImageDraw.Draw(image)

    warm = variant == 2
    for x in range(0, width, 6):
        ratio = x / width
        if warm:
            color = (int(46 + 150 * ratio), int(28 + 60 * ratio), int(50 + 40 * ratio))
        else:
            color = (int(18 + 30 * ratio), int(28 + 88 * ratio), int(58 + 120 * ratio))
        draw.rectangle([x, 0, x + 6, height], fill=color)

    for x in range(0, width + 1, 50):
        draw.line([(x, 0), (x, height)], fill=(30, 40, 60), width=1)
    for y in range(0, height + 1, 50):
        draw.line([(0, y), (width, y)], fill=(30, 40, 60), width=1)
    for x in range(0, width + 1, 200):
        draw.line([(x, 0), (x, height)], fill=(90, 110, 150), width=2)
    for y in range(0, height + 1, 200):
        draw.line([(0, y), (width, y)], fill=(90, 110, 150), width=2)

    center = (width // 2, height // 2)
    for index, radius in enumerate(range(70, 330, 44)):
        shade = max(70, 220 - index * 14)
        tint = (shade, min(255, shade + 40), 230) if warm else (90, shade, 235)
        draw.ellipse(
            [
                center[0] - radius,
                center[1] - radius,
                center[0] + radius,
                center[1] + radius,
            ],
            outline=tint,
            width=4,
        )

    for index, (corner_x, corner_y) in enumerate(
        [(60, 60), (width - 260, 60), (60, height - 200), (width - 260, height - 200)]
    ):
        draw.rounded_rectangle(
            [corner_x, corner_y, corner_x + 200, corner_y + 140],
            radius=18,
            fill=(40 + index * 30, 60, 90 + index * 20),
            outline=(200, 210, 235),
            width=2,
        )

    try:
        big = ImageFont.load_default(size=84)
        small = ImageFont.load_default(size=26)
        tiny = ImageFont.load_default(size=18)
    except TypeError:  # Pillow < 10
        big = small = tiny = ImageFont.load_default()

    draw.text((center[0], center[1] - 30), "CTK-KIT", font=big, fill=(245, 248, 255), anchor="mm")
    draw.text(
        (center[0], center[1] + 60),
        f"IMAGE VIEWER DEMO · {width} x {height}",
        font=small,
        fill=(214, 226, 245),
        anchor="mm",
    )
    for step in range(0, width + 1, 200):
        draw.text((step + 6, 8), str(step), font=tiny, fill=(200, 214, 235))
    for step in range(0, height + 1, 200):
        draw.text((8, step + 6), str(step), font=tiny, fill=(200, 214, 235))
    return image


class ImagePageUI(PageBase):
    """图片页 UI：只建控件，事件留给 ImagePage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "图片")
        self.header.info.configure(text="滚轮缩放 · 拖动平移 · 双击复位")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "滚轮、拖动或点按钮，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_icons,
                self._build_preview,
                self._build_source,
            ],
        )

    def _build_icons(self, area: tk.Misc) -> None:
        """图标库：点一下复制名字；换主题时双色自动跟着换。"""
        box = Card(area, inside_title="图标")
        box.pack(fill="x", pady=15)

        top = box.row(0, fill="x", padx=16, pady=(14, 6))
        self.icon_count = HintLabel(top, f"{len(ICON_NAMES)} 个图标")
        self.icon_count.pack(side="left")

        self.theme = Segmented(
            top,
            values=list(THEMES),
            width=300,
            command=self._on_theme,
        )
        self.theme.pack(side="right")
        # 主题名从 App 取；裸窗口没有主题系统时落在第一项，不报错
        try:
            current = THEME_NAMES.get(self.app.get_theme(), "Mica")
        except Exception:  # noqa: BLE001 - 不是 ctk_kit.App
            current = "Mica"
        self.theme.set(current)

        self.search = SearchBox(box, placeholder="搜索图标名", command=self._on_search)
        self.search.pack(fill="x", padx=16, pady=(0, 10))

        self.icon_grid = ctk.CTkFrame(box, fg_color="transparent")
        self.icon_grid.pack(fill="x", padx=16, pady=(0, 6))
        # 固定 8 列，但让列均分整行宽度，图标居中，不往左边挤
        for column in range(ICON_COLUMNS):
            self.icon_grid.grid_columnconfigure(column, weight=1, uniform="icon")
        self._render_icons(ICON_NAMES)

        code_button(
            box,
            "# 内置图标名见 icon_names()；也可用 register_icon(name, path) 加自己的。\n"
            "# icon(...) 返回 CTkImage，同一张图会自动换深浅两套颜色。\n"
            "\n"
            "box = CTkFrame(frame)\n"
            "for name in icon_names():\n"
            "    CTkLabel(box, image=icon(name, 20), text=name).pack(side=\"left\")\n"
            "\n"
            "# 双色：浅色主题用 color，深色主题用 dark_color\n"
            "logo = CTkLabel(frame, image=icon(\"heart\", 24, color=\"#e5484d\", dark_color=\"#ff8a8a\"))\n"
            "\n"
            "# 自己加图标：源图按图标名找，放进 ctk_kit/Icon/ 或登记\n"
            "register_icon(\"my-logo\", \"my-logo.png\")",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _render_icons(self, names: list[str]) -> None:
        """先把整块清空，再按 8 列重画一遍。"""
        for child in self.icon_grid.winfo_children():
            child.destroy()

        for index, name in enumerate(names):
            column = index % ICON_COLUMNS
            row_index = index // ICON_COLUMNS
            item = ctk.CTkFrame(self.icon_grid, fg_color="transparent", width=84)
            item.grid(row=row_index, column=column, padx=2, pady=2)

            image = icon(name, ICON_SIZE, color=SAMPLE_COLOR, dark_color=SAMPLE_DARK_COLOR)
            badge = ctk.CTkLabel(item, text="", image=image, width=0)
            badge.pack(pady=(6, 2))
            caption = ctk.CTkLabel(item, text=name, text_color=T.COLOR_MUTED, font=T.FONT_TINY)
            caption.pack(pady=(0, 6))

            for widget in (item, badge, caption):
                widget.bind(
                    "<Button-1>",
                    lambda _event, icon_name=name: self._on_icon_click(icon_name),
                )

        self.icon_count.configure(text=f"{len(names)} 个图标")

    def _build_preview(self, area: tk.Misc) -> None:
        """主预览区：缩放 / 平移 / 双击复位，右上角实时显示倍率。"""
        box = Card(area, inside_title="交互预览")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))

        self.fit_button = SecondaryButton(row, "适配窗口")
        self.zoom_in_button = SecondaryButton(row, "放大")
        self.zoom_out_button = SecondaryButton(row, "缩小")
        self.swap_button = SecondaryButton(row, "换一张")

        self.zoom_label = HintLabel(row, "100%")
        for button in (
            self.fit_button,
            self.zoom_in_button,
            self.zoom_out_button,
            self.swap_button,
        ):
            button.pack(side="left", padx=(8, 0))
        self.zoom_label.pack(side="right")
        FieldLabel(row, "倍率", width=44).pack(side="right", padx=(8, 0))

        self.viewer = ImageViewer(
            box,
            height=430,
            min_zoom=1.0,
            max_zoom=8.0,
            empty_text="还没有图片",
        )
        # 内部 canvas 的默认高度会顶掉 height 参数，关掉尺寸传播才能锁住高度。
        self.viewer.pack(fill="x", padx=16, pady=(0, 14))
        self.viewer.pack_propagate(False)
        self.viewer.set_image(_demo_image(1))

        code_button(
            box,
            '# 滚轮以光标为中心缩放；按住左键拖动看局部；双击回到适配窗口。\n'
            '\n'
            'viewer = ImageViewer(box, height=430, min_zoom=1.0, max_zoom=8.0)\n'
            'viewer.set_image(_demo_image(1))   # 路径 / Path / PIL.Image\n'
            'viewer.set_zoom(2.5)               # zoom() 读当前倍数',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_source(self, area: tk.Misc) -> None:
        """图片来源：路径 / Path / PIL.Image，以及空态。"""
        box = Card(area, inside_title="图片来源与空态")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "图片来源", width=68).pack(side="left")

        row = box.row(2, fill="x", padx=16, pady=(0, 8))

        self.fill_button = SecondaryButton(row, "放入示意图")
        self.clear_button = SecondaryButton(row, "清空")
        self.fill_button.pack(side="left", padx=(8, 0))
        self.clear_button.pack(side="left", padx=(8, 0))

        self.empty_viewer = ImageViewer(
            box,
            height=200,
            empty_text="点上面的「放入示意图」试试",
        )
        self.empty_viewer.pack(fill="x", padx=16, pady=(0, 14))
        self.empty_viewer.pack_propagate(False)

        code_button(
            box,
            '# 路径 / pathlib.Path / PIL.Image 都可以传；传 None 回到空态。\n'
            '# 空态只显示 empty_text，拖拽和滚轮都不响应。\n'
            '\n'
            'viewer = ImageViewer(box, height=200, empty_text="还没有图片")\n'
            'viewer.set_image(None)   # 清空后只显示 empty_text',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class ImagePage(ImagePageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.variant = 1
        self._all_icons = ICON_NAMES
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮、换图与缩放回调。"""
        self.fit_button.configure(command=self._fit)
        self.zoom_in_button.configure(command=self._zoom_in)
        self.zoom_out_button.configure(command=self._zoom_out)
        self.swap_button.configure(command=self._swap)
        self.fill_button.configure(command=self._fill_empty)
        self.clear_button.configure(command=self._clear_empty)

        # ImageViewer 的 on_zoom 只能在构造时传入，没有公开的 setter；
        # 这里统一在事件类里接上，倍率变化就能写回底部回显条。
        self.viewer._on_zoom = self._on_zoom
        self.empty_viewer._on_zoom = self._on_empty_zoom

    def _fit(self) -> None:
        """回到适配窗口。"""
        self.viewer.fit()
        self._show("回到适配窗口（倍率 100%）")

    def _zoom_in(self) -> None:
        """以画布中心放大 1.3 倍，到上限就停在 800%。"""
        before = self.viewer.zoom()
        self.viewer.set_zoom(before * 1.3)
        if abs(self.viewer.zoom() - before) < 1e-6:
            self._show("已经是最大倍率 800%")

    def _zoom_out(self) -> None:
        """以画布中心缩小 1.3 倍，min_zoom=1.0 时最小就是适配窗口。"""
        before = self.viewer.zoom()
        self.viewer.set_zoom(before / 1.3)
        if abs(self.viewer.zoom() - before) < 1e-6:
            self._show("已经是最小倍率 100%（适配窗口）")

    def _swap(self) -> None:
        """在第 1 / 2 张示意图之间切换。"""
        self.variant = 2 if self.variant == 1 else 1
        self.viewer.set_image(_demo_image(self.variant))
        self._show(f"换成了第 {self.variant} 张示意图")

    def _fill_empty(self) -> None:
        """给空态区域也放一张图。"""
        self.empty_viewer.set_image(_demo_image(2))
        self._show("空态区域放进了一张图；set_image 之后自动 fit")

    def _clear_empty(self) -> None:
        """清空空态区域，回到 empty_text。"""
        self.empty_viewer.set_image(None)
        self._show("已清空：空态区域重新显示 empty_text")

    def _on_zoom(self, value: float) -> None:
        """主预览的倍率回调：更新角标并回显。"""
        text = f"{value * 100:.0f}%"
        self.zoom_label.configure(text=text)
        self._show(f"当前倍率 {text}")

    def _on_empty_zoom(self, value: float) -> None:
        """空态区域的倍率回调：只写回显条，不抢主预览的角标。"""
        if self.empty_viewer._original is None:
            return
        self._show(f"空态区域的当前倍率 {value * 100:.0f}%")

    def _on_search(self, keyword: str) -> None:
        """按名字过滤，空串恢复全部。"""
        text = keyword.strip().lower()
        names = self._all_icons if not text else [name for name in self._all_icons if text in name]
        self._render_icons(names)
        if text and not names:
            self._show(f"没有名字含「{keyword.strip()}」的图标")

    def _on_icon_click(self, name: str) -> None:
        """把图标名复制到剪贴板。"""
        self.app.clipboard_clear()
        self.app.clipboard_append(name)
        notify = getattr(self.app, "notify", None)
        if notify is not None:
            notify(f"已复制 {name}", level="success")
        self._show(f"已复制图标名：{name}")

    def _on_theme(self, segmented: Segmented) -> None:
        """切换主题，图标双色自动跟着换。"""
        set_theme = getattr(self.app, "set_theme", None)
        if set_theme is not None:
            set_theme(THEME_NAMES[segmented.get_label()])

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
