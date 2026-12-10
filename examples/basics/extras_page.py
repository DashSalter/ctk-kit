"""组件页：徽标、分页、步骤、头像、浮层等零散组件。

``Tooltip`` / ``SearchBox`` 的演示分别在「提示」「输入」页，页签在「导航」页。
"""

from __future__ import annotations

import datetime as dt
import tkinter as tk

from ctk_kit import (
    Avatar,
    Badge,
    Breadcrumb,
    Card,
    ColorDialog,
    ColorPicker,
    CTkLabel,
    CTkEntry,
    FieldLabel,
    Frame,
    HintLabel,
    MenuBar,
    PageBase,
    PageHeader,
    Pagination,
    Popover,
    PrimaryButton,
    Row,
    Scrollable,
    Segmented,
    Shape,
    Skeleton,
    SoftButton,
    Splitter,
    StatusBar,
    Stepper,
    Steps,
    Tag,
    Timeline,
    Wizard,
    tokens as T,
)
from code_block import code_button

_BADGE_TEXT = ["点我换文字", "已同步", "3", "草稿", "待处理"]


def _wizard_name(parent: tk.Misc, _wizard: Wizard) -> None:
    """向导第一步：一个名称输入框。"""
    CTkLabel(parent, text="第一步：给备份任务起个名字。").pack(anchor="w")
    CTkEntry(parent, placeholder="例如：每周备份").pack(fill="x", pady=(8, 0))


def _wizard_confirm(parent: tk.Misc, _wizard: Wizard) -> None:
    """向导第二步：一句确认。"""
    CTkLabel(parent, text="第二步：确认后开始。").pack(anchor="w")


class ExtrasPageUI(PageBase):
    """组件页 UI：只建控件，事件留给 ExtrasPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "组件")
        self.header.info.configure(
            text="徽标、形状、提示、分页、日期、区间、步骤、头像、分栏、浮层"
        )

        self.feedback = HintLabel(self, "翻页、点徽标、把鼠标停在按钮上试试")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self._build_cards(area)

        self._badge_index = 0
        self._skeleton_on = True

    def _build_cards(self, area: tk.Misc) -> None:
        """按顺序建 9 张卡片；前 3 张同步，其余分帧。"""
        self.build_cards(
            area,
            [
                self._build_badges,
                self._build_shapes,
                self._build_pagination,
                self._build_steps,
                self._build_avatar_path,
                self._build_skeleton_split,
                self._build_popover_color,
                self._build_status,
                self._build_menubar,
            ],
        )

    def _build_badges(self, area: tk.Misc) -> None:
        """三种形态、语义色、尺寸和状态点。"""
        box = Card(area, inside_title="徽标与标签")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 6))
        badges = [
            Badge(row, text, color=color)
            for text, color in (
                ("已同步", "success"),
                ("进行中", "accent"),
                ("待处理", "warning"),
                ("失败", "danger"),
                ("草稿", "neutral"),
            )
        ]
        for badge in badges:
            badge.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 6))
        solid_badges = [
            Badge(row, text, color=color, variant="solid")
            for text, color in (
                ("成功", "success"),
                ("主色", "accent"),
                ("警告", "warning"),
                ("危险", "danger"),
                ("中性", "neutral"),
            )
        ]
        for badge in solid_badges:
            badge.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        Tag(row, "描边标签", variant="outline").pack(side="left", padx=(8, 0))
        Badge(row, "sm", size="sm").pack(side="left", padx=(8, 0))
        dot_badges = [
            Badge(row, dot=True, color=color)
            for color in ("success", "warning", "danger")
        ]
        for badge in dot_badges:
            badge.pack(side="left", padx=(5, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 14))
        self.badge_demo = Badge(row, _BADGE_TEXT[0], color="accent")
        self.badge_demo.pack(side="left")
        self.badge_demo.configure(cursor="hand2")
        code_button(
            box,
            "# soft 是淡底、solid 是实底、outline 只描边；\n"
            "# dot=True 只画圆点。\n"
            "\n"
            '# Badge(row, "点我换文字", color="accent")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_shapes(self, area: tk.Misc) -> None:
        """矢量形状：预览、全部形状小样，以及尺寸 / 颜色 / 描边的实时调节。"""
        box = Card(area, inside_title="形状")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.shape_preview = Shape(
            row,
            shape="circle",
            size=56,
            color="accent",
            border_width=0,
        )
        self.shape_preview.pack(side="left", padx=(0, 18))
        gallery = [
            ("circle", "success"),
            ("square", "accent"),
            ("triangle", "warning"),
            ("diamond", "danger"),
            ("hexagon", "info"),
            ("star", "neutral"),
        ]
        for kind, color in gallery:
            Shape(row, shape=kind, size=22, color=color).pack(side="left", padx=(0, 8))
        self.shape_hint = HintLabel(
            row,
            f"56px · {T.COLOR_ACCENT} · 描边 0px · 镂空 0px",
        )
        self.shape_hint.pack(side="left", padx=(14, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "形状").pack(side="left")
        self.shape_choice = Segmented(
            row,
            values={
                "圆形": "circle",
                "方形": "square",
                "三角": "triangle",
                "菱形": "diamond",
                "六边": "hexagon",
                "星形": "star",
            },
            width=430,
            command=self._on_shape_kind,
        )
        self.shape_choice.pack(side="left", padx=(10, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "大小").pack(side="left")
        self.shape_size = Stepper(
            row,
            start=16,
            to=96,
            increment=4,
            value=56,
            suffix="px",
            width=150,
            command=self._on_shape_size,
        )
        self.shape_size.pack(side="left", padx=(10, 0))
        FieldLabel(row, "描边厚度").pack(side="left", padx=(24, 0))
        self.shape_border = Stepper(
            row,
            start=0,
            to=8,
            increment=1,
            value=0,
            suffix="px",
            width=130,
            command=self._on_shape_border,
        )
        self.shape_border.pack(side="left", padx=(10, 0))
        FieldLabel(row, "镂空").pack(side="left", padx=(24, 0))
        self.shape_hole = Stepper(
            row,
            start=0,
            to=88,
            increment=4,
            value=0,
            suffix="px",
            width=130,
            command=self._on_shape_hole,
        )
        self.shape_hole.pack(side="left", padx=(10, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "填充色").pack(side="left")
        self.shape_color = ColorPicker(
            row,
            value=T.COLOR_ACCENT,
            command=self._on_shape_color,
        )
        self.shape_color.pack(side="left", padx=(10, 0))
        FieldLabel(row, "描边颜色").pack(side="left", padx=(24, 0))
        self.shape_border_color = ColorPicker(
            row,
            value=T.COLOR_BORDER_INPUT,
            command=self._on_shape_border_color,
        )
        self.shape_border_color.pack(side="left", padx=(10, 0))
        FieldLabel(row, "文字颜色").pack(side="left", padx=(24, 0))
        self.shape_text_color = ColorPicker(
            row,
            value=T.COLOR_TEXT,
            command=self._on_shape_text_color,
        )
        self.shape_text_color.pack(side="left", padx=(10, 0))

        row = box.row(5, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "中间文字").pack(side="left")
        self.shape_text_var = tk.StringVar()
        self.shape_text = CTkEntry(
            row,
            textvariable=self.shape_text_var,
            placeholder_text="数字 / 字母 / 中文，留空不显示",
            width=260,
            height=34,
        )
        self.shape_text.pack(side="left", padx=(10, 0))
        self.shape_text_var.trace_add("write", self._on_shape_text)
        FieldLabel(row, "文字大小").pack(side="left", padx=(24, 0))
        self.shape_text_offset = Stepper(
            row,
            start=-12,
            to=24,
            increment=1,
            value=0,
            suffix="px",
            width=130,
            command=self._on_shape_text_offset,
        )
        self.shape_text_offset.pack(side="left", padx=(10, 0))
        HintLabel(row, "文字大小是相对形状大小的偏移").pack(side="left", padx=(12, 0))

        row = box.row(6, fill="x", padx=16, pady=(0, 14))
        HintLabel(
            row,
            "Shape 用 Pillow 4 倍超采样绘制，圆边与斜边没有锯齿；"
            "尺寸、镂空、填充色、描边、中间文字（含字号偏移）都能实时改。",
        ).pack(side="left")

        code_button(
            box,
            "# 默认圆；也可以 square / triangle / diamond / hexagon / star\n"
            "# 颜色支持语义名（accent / success / warning / danger …）或 hex\n"
            "\n"
            'shape = Shape(row, shape="circle", size=56, color="accent")\n'
            "\n"
            "shape.set_shape(\"triangle\")      # 换形状\n"
            "shape.set_size(72)              # 改大小\n"
            "shape.set_color(\"#4ade80\")      # 改填充色\n"
            "shape.set_border_width(2)       # 描边厚度\n"
            "shape.set_border_color(\"#ffffff\")  # 描边颜色\n"
            "shape.set_hole_size(32)         # 镂空成圆环\n"
            "shape.set_text(\"42\")            # 中间文字\n"
            "shape.set_text_color(\"#ffffff\")   # 文字颜色\n"
            "shape.set_text_offset(4)        # 字号偏移（相对形状大小）",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_pagination(self, area: tk.Misc) -> None:
        """页码条 + 代码改页 / 清空数据的对照。"""
        box = Card(area, inside_title="分页条")
        box.pack(fill="x", pady=15)

        self.pager = Pagination(box, total=238, page_size=20, show_total=True)
        self.pager.pack(fill="x", padx=16, pady=(14, 8))

        self.page_hint = HintLabel(box, "当前第 1 / 12 页")
        self.page_hint.pack(fill="x", padx=16, pady=(0, 8))

        row = box.row(1, fill="x", padx=16, pady=(0, 8))
        self.page5 = SoftButton(row, "代码跳到第 5 页")
        self.clear_btn = SoftButton(row, "清空数据")
        self.restore_btn = SoftButton(row, "恢复 238 条")
        for button in (self.page5, self.clear_btn, self.restore_btn):
            button.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 14))
        self.size10 = SoftButton(row, "每页 10 条")
        self.size20 = SoftButton(row, "每页 20 条")
        self.size50 = SoftButton(row, "每页 50 条")
        for button in (self.size10, self.size20, self.size50):
            button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 238 条、每页 20 条，共 12 页；\n"
            "# 点页码只更新回显，不重新请求。\n"
            "\n"
            "pager = Pagination(box, total=238, page_size=20, command=on_page)\n"
            "pager.set_page(5)        # 代码改页，不触发 command\n"
            "pager.set_total(0)       # 清空后只剩 1 页",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_steps(self, area: tk.Misc) -> None:
        """步骤条 + 两步向导。"""
        box = Card(area, inside_title="步骤与向导")
        box.pack(fill="x", pady=15)

        self.steps = Steps(
            box,
            steps=["选择文件", "设置参数", "开始备份"],
            current=2,
            clickable=True,
        )
        self.steps.pack(fill="x", padx=16, pady=(14, 10))

        self.wizard = Wizard(
            box,
            steps=[("填写名称", _wizard_name), ("确认", _wizard_confirm)],
        )
        self.wizard.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# Steps 展示进度，clickable=True 可点；\n"
            "# Wizard 每步内容由构建函数现建。\n"
            "\n"
            'Steps(box, steps=["选择文件", "设置参数", "开始备份"], current=2)\n'
            'wizard = Wizard(box, steps=[("填写名称", page1), ("确认", page2)])\n'
            'wizard.pack(fill="x")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_avatar_path(self, area: tk.Misc) -> None:
        """头像、面包屑与时间线。"""
        box = Card(area, inside_title="头像、面包屑与时间线")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 10))
        avatars = [
            Avatar(row, text="ZK", size=44, status="online"),
            Avatar(row, text="李", size=44, color="success", status="busy"),
            Avatar(row, text="AI", size=44, color="warning", status="away"),
            Avatar(row, text="?", size=44, color="neutral", status="offline"),
        ]
        for avatar in avatars:
            avatar.pack(side="left", padx=(10, 0))

        self.crumb = Breadcrumb(
            box,
            items=["首页", ("文档", "docs"), ("组件", "extras")],
            command=self._on_crumb,
        )
        self.crumb.pack(fill="x", padx=16, pady=(0, 10))

        self.timeline = Timeline(
            box,
            items=[
                ("创建仓库", "ctk-kit 第一次提交", "09:12"),
                ("补齐组件", "第一档、第二档完成", "11:40"),
                {
                    "title": "发布 0.9.2",
                    "description": "等待验收",
                    "time": "进行中",
                    "active": True,
                },
            ],
        )
        self.timeline.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 头像右下角的状态点表示在线状态；面包屑中间层级可点；\n"
            "# 时间线用圆点和竖线串起来。\n"
            "\n"
            'Avatar(row, text="ZK", size=44, status="online")\n'
            "\n"
            'Breadcrumb(box, items=["首页", ("文档", "docs")], command=on_nav)\n'
            'Timeline(box, items=[("创建仓库", "第一次提交", "09:12")])',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_skeleton_split(self, area: tk.Misc) -> None:
        """骨架屏 + 分栏。"""
        box = Card(area, inside_title="骨架屏与分栏")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.skeleton1 = Skeleton(row, width=220, height=14)
        self.skeleton2 = Skeleton(row, width=120, height=14)
        self.skeleton_btn = SoftButton(row, "暂停呼吸")
        self.skeleton1.pack(side="left")
        self.skeleton2.pack(side="left", padx=(10, 0))
        self.skeleton_btn.pack(side="right")

        self.split = Splitter(
            box,
            height=140,
            initial=0.45,
            min_size=80,
            command=self._on_split,
        )
        self.split.pack(fill="x", padx=16, pady=(0, 14))
        CTkLabel(self.split.first, text="左侧面板").pack(expand=True)
        CTkLabel(self.split.second, text="右侧面板").pack(expand=True)

        code_button(
            box,
            "# 加载中的占位可以用骨架屏；\n"
            "# 分栏拖动中间手柄，比例会回显到页面底部。\n"
            "\n"
            "Skeleton(box, width=220, height=14)          # start() / stop()\n"
            "split = Splitter(box, height=140, initial=0.45, min_size=80)\n"
            'split.pack(fill="x")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_popover_color(self, area: tk.Misc) -> None:
        """浮动卡片 + 颜色选择。"""
        box = Card(area, inside_title="浮动卡片与颜色")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 10))
        self.filter_button = SoftButton(row, "筛选条件")
        self.acrylic_button = SoftButton(row, "系统玻璃")
        self.color_picker = ColorPicker(row, value="#2563eb", command=self._on_color)
        self.color_hint = HintLabel(row, "#2563eb")
        for button in (self.filter_button, self.acrylic_button):
            button.pack(side="left", padx=(10, 0))
        self.color_picker.pack(side="left", padx=(12, 0))
        self.color_hint.pack(side="left", padx=(10, 0))

        dialog_row = box.row(2, fill="x", padx=16, pady=(0, 14))
        self.color_dialog_button = SoftButton(dialog_row, "取色面板…")
        self.color_dialog_hint = HintLabel(dialog_row, "#2563eb")
        self.color_dialog_button.pack(side="left", padx=(10, 0))
        self.color_dialog_hint.pack(side="left", padx=(10, 0))

        self.popover = Popover(
            self.filter_button,
            content=self._build_filter_popover,
            width=220,
        )
        self.acrylic_popover = Popover(
            self.acrylic_button,
            content=self._build_acrylic_popover,
            width=240,
            acrylic=True,
        )

        code_button(
            box,
            "# Popover 点按钮弹出，点外面关闭；\n"
            "# ColorPicker 选完色回显 hex；「取色面板…」打开完整色板，\n"
            "# 支持 RGB / HSV / HSL 与 hex 输入。\n"
            "\n"
            'ColorPicker(row, value="#2563eb", command=on_color)\n'
            "\n"
            "popover = Popover(button, content=build_form)\n"
            "Popover(button, acrylic=True, content=build_form)      # 系统玻璃\n"
            'picked = ColorDialog(card, value="#2563eb").show()     # 取消返回 None',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_status(self, area: tk.Misc) -> None:
        """状态栏 + 三档色调。"""
        box = Card(area, inside_title="状态栏")
        box.pack(fill="x", pady=15)

        self.status = StatusBar(box, text="就绪", right="ctk-kit 0.9.2")
        self.status.pack(fill="x", padx=16, pady=(14, 14))

        row = box.row(1, fill="x", padx=16, pady=(0, 14))
        tone_buttons = [
            SoftButton(
                row,
                text,
                command=lambda label=text, value=tone: self._set_tone(value, label),
            )
            for text, tone in (
                ("保存成功", "success"),
                ("注意", "warning"),
                ("出错", "danger"),
            )
        ]
        for button in tone_buttons:
            button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 状态栏左侧是状态点 + 文字，右侧一般放版本号。\n"
            "\n"
            'StatusBar(box, text="就绪", right="v0.9.2")\n'
            'status.set_text("保存成功", tone="success")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_menubar(self, area: tk.Misc) -> None:
        """菜单栏，下拉复用 ContextMenu。"""
        box = Card(area, inside_title="菜单栏")
        box.pack(fill="x", pady=15)

        self.menubar = MenuBar(box)
        self.menubar.pack(fill="x", padx=16, pady=(14, 14))

        code_button(
            box,
            "# 菜单栏放在内容顶部，下拉的样式、分隔线和快捷键复用右键菜单。\n"
            "\n"
            "bar = MenuBar(box)\n"
            'bar.add_menu("文件", [("新建", new_file), ("打开", open_file),\n'
            '                      ("退出", quit_app)])',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class ExtrasPage(ExtrasPageUI):
    """事件类：等卡片全部建完再自动调用 bind_events()。"""

    #: 前 3 张卡片同步建，其余分帧；启动遮罩会跳过这一页。
    cards_first = 3

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        # 卡片是分帧补建的，等队列清空后再统一绑事件
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """挂徽标点击、分页按钮和其余交互（悬停提示已搬到「提示」页）。"""
        self.badge_demo.on_click(self._cycle_badge)
        self.pager.configure(command=self._on_page)
        self.page5.configure(command=self._jump_five)
        self.clear_btn.configure(command=self._clear)
        self.restore_btn.configure(command=self._restore)
        self.size10.configure(command=lambda: self._set_size(10))
        self.size20.configure(command=lambda: self._set_size(20))
        self.size50.configure(command=lambda: self._set_size(50))
        self.steps.configure(command=self._on_step)
        self.wizard.configure(command=self._on_finish)
        self.skeleton_btn.configure(command=self._toggle_skeleton)
        self.color_dialog_button.configure(command=self._on_color_dialog)
        self.menubar.add_menu(
            "文件",
            [
                ("新建", lambda: self._menu("新建")),
                ("打开", lambda: self._menu("打开")),
                "-",
                ("退出", lambda: self._menu("退出（示例不真退）")),
            ],
        )
        self.menubar.add_menu(
            "编辑",
            [
                ("复制", lambda: self._menu("复制")),
                ("粘贴", lambda: self._menu("粘贴")),
            ],
        )

    def _on_page(self, page: int) -> None:
        """用户点页码：更新页数和回显。"""
        self._sync_page_hint()
        self.feedback.configure(text=f"翻到第 {page} 页，这里可以接着请求数据")

    def _cycle_badge(self, _event: tk.Event) -> None:
        """点徽标换一段文字，演示 set_text。"""
        self._badge_index = (self._badge_index + 1) % len(_BADGE_TEXT)
        text = _BADGE_TEXT[self._badge_index]
        self.badge_demo.set_text(text)
        self.feedback.configure(text=f"徽标文字换成「{text}」")

    def _jump_five(self) -> None:
        """代码改页，不触发 command。"""
        self.pager.set_page(5)
        self._sync_page_hint()
        self.feedback.configure(text="set_page(5)：已跳到第 5 页，没有触发 command")

    def _clear(self) -> None:
        """清空数据，只剩第 1 页。"""
        self.pager.set_total(0)
        self._sync_page_hint()
        self.feedback.configure(text="set_total(0)：只剩第 1 页")

    def _restore(self) -> None:
        """恢复 238 条。"""
        self.pager.set_total(238)
        self._sync_page_hint()
        self.feedback.configure(text="set_total(238)：12 页回来了")

    def _set_size(self, size: int) -> None:
        """改每页条数，页数跟着变。"""
        self.pager.set_page_size(size)
        self._sync_page_hint()
        self.feedback.configure(
            text=f"set_page_size({size})：238 条变成 {self.pager.pages} 页"
        )

    def _sync_page_hint(self) -> None:
        """把页码回显同步到分页条。"""
        self.page_hint.configure(
            text=f"当前第 {self.pager.page} / {self.pager.pages} 页"
        )

    def _on_step(self, step: int) -> None:
        """点步骤条上的某一步。"""
        self.feedback.configure(text=f"步骤条点到第 {step} 步")

    def _on_finish(self, _wizard: Wizard) -> None:
        """向导最后一页点了完成。"""
        self.feedback.configure(text="向导完成，可以开始备份了")

    def _on_crumb(self, value: str) -> None:
        """点了面包屑的中间层级。"""
        self.feedback.configure(text=f"面包屑点到 {value}")

    def _on_color(self, color: str) -> None:
        """色板里选了一个颜色。"""
        self.color_hint.configure(text=color)
        self.feedback.configure(text=f"选中颜色 {color}")

    # ---- 形状 ----
    def _on_shape_kind(self, _segmented: Segmented) -> None:
        """分段控件换形状。"""
        self.shape_preview.set_shape(self.shape_choice.get())
        self._sync_shape_hint()

    def _on_shape_size(self, value) -> None:
        """步进器改外接方框边长。"""
        self.shape_preview.set_size(int(round(float(value))))
        self._sync_shape_hint()

    def _on_shape_color(self, color: str) -> None:
        """改填充色。"""
        self.shape_preview.set_color(color)
        self._sync_shape_hint()

    def _on_shape_border(self, value) -> None:
        """改描边厚度。"""
        self.shape_preview.set_border_width(int(round(float(value))))
        self._sync_shape_hint()

    def _on_shape_border_color(self, color: str) -> None:
        """改描边颜色。"""
        self.shape_preview.set_border_color(color)
        self._sync_shape_hint()

    def _on_shape_hole(self, value) -> None:
        """改中间镂空大小。"""
        self.shape_preview.set_hole_size(int(round(float(value))))
        self._sync_shape_hint()

    def _on_shape_text(self, *_args) -> None:
        """输入框里的文字变化。"""
        self.shape_preview.set_text(self.shape_text_var.get())
        self._sync_shape_hint()

    def _on_shape_text_color(self, color: str) -> None:
        """改中间文字颜色。"""
        self.shape_preview.set_text_color(color)
        self._sync_shape_hint()

    def _on_shape_text_offset(self, value) -> None:
        """改文字字号偏移；正数变大、负数变小。"""
        self.shape_preview.set_text_offset(int(round(float(value))))
        self._sync_shape_hint()

    def _sync_shape_hint(self) -> None:
        """把形状当前参数写回预览右侧的说明。"""
        shape = self.shape_preview
        hint = (
            f"{shape.get_size()}px · {shape.get_color()} · "
            f"描边 {shape.get_border_width()}px · 镂空 {shape.get_hole_size()}px"
        )
        if shape.get_text():
            hint += f" · 文字 {shape.get_text()}"
        self.shape_hint.configure(text=hint)

    def _on_color_dialog(self) -> None:
        """打开完整取色面板，选完回显。"""
        color = ColorDialog(
            self,
            value=self.color_picker.get(),
            title="选择颜色",
        ).show()
        if color:
            self.color_dialog_hint.configure(text=color)
            self.feedback.configure(text=f"取色面板选中 {color}")

    def _on_split(self, ratio: float) -> None:
        """拖动分栏手柄松开。"""
        self.feedback.configure(text=f"分栏比例 {ratio:.0%}")

    def _toggle_skeleton(self) -> None:
        """暂停 / 继续骨架屏动画。"""
        if self._skeleton_on:
            self.skeleton1.stop()
            self.skeleton2.stop()
            self.skeleton_btn.configure(text="继续呼吸")
            self._skeleton_on = False
            self.feedback.configure(text="骨架屏动画停住")
        else:
            self.skeleton1.start()
            self.skeleton2.start()
            self.skeleton_btn.configure(text="暂停呼吸")
            self._skeleton_on = True
            self.feedback.configure(text="骨架屏继续呼吸")

    def _set_tone(self, tone: str, label: str) -> None:
        """切状态栏的文字和圆点颜色。"""
        self.status.set_text(label, tone=tone)
        self.feedback.configure(text=f"状态栏：{label}")

    def _menu(self, label: str) -> None:
        """点菜单项。"""
        self.feedback.configure(text=f"菜单项：{label}")

    def _build_filter_popover(self, parent: tk.Misc) -> None:
        """Popover 的内容：一个输入框 + 应用按钮。"""
        CTkLabel(parent, text="关键词").pack(anchor="w")
        self.filter_entry = CTkEntry(parent, placeholder="输入后点应用")
        self.filter_entry.pack(fill="x", pady=(6, 10))
        PrimaryButton(parent, "应用", command=self._apply_filter).pack(anchor="e")

    def _apply_filter(self) -> None:
        """点弹层里的应用：回显并收起。"""
        text = self.filter_entry.get().strip()
        self.feedback.configure(text=f"筛选：{text or '（空）'}")
        self.popover.hide()

    def _build_acrylic_popover(self, parent: tk.Misc) -> None:
        """系统玻璃弹层的内容。"""
        CTkLabel(parent, text="系统玻璃").pack(anchor="w")
        HintLabel(
            parent,
            "整块直接透出背后内容；窗口拿到焦点才模糊。",
        ).pack(fill="x", pady=(6, 10))
        PrimaryButton(parent, "知道了", command=self._close_acrylic).pack(anchor="e")

    def _close_acrylic(self) -> None:
        self.acrylic_popover.hide()
        self.feedback.configure(text="系统玻璃弹层：已收起")
