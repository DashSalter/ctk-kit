"""下拉页：单选、多选标签、层级树三种下拉样式。

面板行为一致（跟随窗口、贴边翻转、自动收起），差别只在候选与取值方式。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Card,
    CTkEntry,
    CTkOptionMenu,
    DropField,
    FieldLabel,
    FlatButton,
    HintLabel,
    PageBase,
    PageHeader,
    Scrollable,
    Stepper,
    TagSelectField,
    TreeSelectField,
)
from code_block import code_button

#: 单选的候选。
SINGLE_VALUES = ["选项 A", "选项 B", "选项 C"]
PRESET_VALUES = ["Alpha", "Beta", "Gamma"]

#: 多选标签的候选：故意多给几个，用来试横向滚动。
TAG_VALUES = [
    "Python",
    "Java",
    "Go",
    "Rust",
    "C++",
    "Kotlin",
    "Swift",
    "PHP",
    "Ruby",
    "Lua",
]

#: 带标签的候选：值是文件名，标签是大小 / 类型。
TAGGED_VALUES = ["报告.pdf", "数据.xlsx", "照片.png"]

_TAGGED_TAGS = {
    "报告.pdf": ["1.2 MB", "PDF"],
    "数据.xlsx": ["3.4 MB", "Excel"],
}

#: 层级树示例：字符串是叶子，``("分组", [...])`` 展开为子项。
TREE_VALUES = [
    "A1",
    "B2",
    ("层级 C", ["C1", "C2", "C3", ("更深一层", ["D1", "D2"])]),
    ("层级 E", ["E1", "E2"]),
]


def _single_values() -> list[str]:
    """单选的候选。"""
    return SINGLE_VALUES


def _preset_values() -> list[str]:
    """带预设值那一个的候选。"""
    return PRESET_VALUES


def _tag_values() -> list[str]:
    """多选标签的候选。"""
    return TAG_VALUES


def _tree_values() -> list:
    """层级树的候选。"""
    return TREE_VALUES


class SelectPageUI(PageBase):
    """下拉页 UI：只建控件，事件留给 SelectPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "下拉")
        self.header.info.configure(text="单选 / 选项菜单 / 候选标签 / 多选标签 / 层级树 / 只能选择")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "点开任意下拉，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_single,
                self._build_option_menu,
                self._build_select_only,
                self._build_tagged,
                self._build_tags,
                self._build_tree,
                self._build_height,
            ],
        )

    def _build_single(self, area: tk.Misc) -> None:
        """单选：普通与带预设值两种。"""
        box = Card(area, inside_title="单选")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "普通").pack(side="left", anchor="nw")
        self.single = DropField(
            row,
            values_provider=_single_values,
            command=self._on_single,
            placeholder="点右侧箭头选择",
            width=300,
        )
        self.single.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "预设值").pack(side="left", anchor="nw")
        self.preset = DropField(
            row,
            values_provider=_preset_values,
            command=self._on_single,
            placeholder="点右侧箭头选择",
            width=300,
        )
        self.preset.pack(side="left", padx=(8, 0))
        self.preset.set("Alpha")

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "禁用项").pack(side="left", anchor="nw")
        self.disabled_field = DropField(
            row,
            values_provider=_preset_values,
            placeholder="Beta 一开始就是禁用的",
            disabled=["Beta"],
            width=300,
        )
        self.disabled_field.pack(side="left", padx=(8, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 14))
        self.disabled_button = FlatButton(row, "解除 Beta", self._on_toggle_disabled)
        self.disabled_button.pack(side="left")

        code_button(
            box,
            "# 禁用的候选项置灰、点不了：disable() / enable() / is_disabled() /\n"
            "# get_disabled() / set_disabled() / clear_disabled()。\n"
            "\n"
            "# 普通单选，command 在选中时回调\n"
            "field = DropField(row, values_provider=_single_values, command=on_pick)\n"
            "\n"
            "# 直接写入预设值\n"
            'field.set("Alpha")\n'
            "\n"
            "# 禁用某个候选，置灰、点不了\n"
            'field.disable("Beta")\n'
            "\n"
            "# 只能选、不能输入：点输入框或箭头都只展开候选\n"
            "locked = DropField(row, values_provider=_single_values,\n"
            "                   select_only=True)",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_option_menu(self, area: tk.Misc) -> None:
        """CTkOptionMenu：接口照旧，菜单和箭头换成当前下拉样式。"""
        box = Card(area, inside_title="选项菜单（CTkOptionMenu）")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "菜单").pack(side="left", anchor="nw")
        self.option_menu = CTkOptionMenu(
            row,
            values=["列表", "网格", "紧凑"],
            width=300,
            command=self._on_option_menu,
        )
        self.option_menu.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "预设值").pack(side="left", anchor="nw")
        self.option_menu_preset = CTkOptionMenu(
            row,
            values=["Alpha", "Beta", "Gamma"],
            width=300,
        )
        self.option_menu_preset.set("Beta")
        self.option_menu_preset.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "禁用").pack(side="left", anchor="nw")
        self.option_menu_disabled = CTkOptionMenu(
            row,
            values=["只读", "不可选"],
            width=300,
            state="disabled",
        )
        self.option_menu_disabled.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 接口与 customtkinter 的 CTkOptionMenu 一致，弹出菜单和箭头换成当前下拉样式。\n"
            'menu = CTkOptionMenu(row, values=["列表", "网格", "紧凑"], command=on_pick)\n'
            "\n"
            "# 读写 / 预设值\n"
            'menu.set("网格")\n'
            "menu.get()\n"
            "\n"
            "# 禁用\n"
            'menu.configure(state="disabled")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_select_only(self, area: tk.Misc) -> None:
        """只能选择：输入框只读，只能从下拉 / 层级里点。"""
        box = Card(area, inside_title="只能选择")
        box.pack(fill="x", pady=15)

        HintLabel(
            box,
            "select_only=True：输入框只读，点输入框或箭头都能展开候选；不能键入或粘贴。",
        ).pack(fill="x", padx=16, pady=(14, 8))

        row = box.row(1, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "单选").pack(side="left", anchor="nw")
        self.locked_single = DropField(
            row,
            values_provider=_single_values,
            command=self._on_locked_single,
            placeholder="只能从下拉里选",
            select_only=True,
            width=300,
        )
        self.locked_single.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "层级").pack(side="left", anchor="nw")
        self.locked_tree = TreeSelectField(
            row,
            values_provider=_tree_values,
            command=self._on_locked_tree,
            placeholder="只能从层级里选",
            select_only=True,
        )
        self.locked_tree.pack(side="left", padx=(8, 0))

        self.locked_value = HintLabel(box, "已选：（还没选）")
        self.locked_value.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# select_only=True：输入框只读，只能点候选；程序仍可 set()\n"
            "\n"
            "field = DropField(row, values_provider=_single_values,\n"
            "                  select_only=True)\n"
            "tree = TreeSelectField(row, values_provider=_tree_values,\n"
            "                       select_only=True)\n"
            "\n"
            "# 用代码写值不受影响\n"
            'field.set("选项 A")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_tagged(self, area: tk.Misc) -> None:
        """带标签的候选：标签画在每一行右侧。"""
        box = Card(area, inside_title="候选标签")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "文件").pack(side="left", anchor="nw")
        self.tagged = DropField(
            row,
            values=TAGGED_VALUES,
            tags=dict(_TAGGED_TAGS),
            command=self._on_tagged,
            placeholder="点右侧箭头看标签",
            width=300,
        )
        self.tagged.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        self.tagged_button = FlatButton(row, "给 照片.png 补标签", self._on_add_tag)
        self.tagged_button.pack(side="left")

        self.tagged_value = HintLabel(box, "标签：（还没选）")
        self.tagged_value.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# tags 是「候选 → 标签列表」的字典，画在候选行右侧；get() 仍只返回值本身，\n"
            "# 标签用 get_tags(value) / get_current_tags() 读，set_tag() 单独补一行。\n"
            "\n"
            "# 候选带标签\n"
            'field = DropField(row, values=["报告.pdf"], tags={"报告.pdf": ["PDF"]})\n'
            "\n"
            "# 读这一行的标签\n"
            'field.get_tags("报告.pdf")\n'
            "\n"
            "# 单独补一行标签\n"
            'field.set_tag("照片.png", ["860 KB", "PNG"])',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_tags(self, area: tk.Misc) -> None:
        """多选标签：选中的值变成标签排进框里。"""
        box = Card(area, inside_title="多选标签")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "语言").pack(side="left", anchor="nw")
        self.tags = TagSelectField(
            row,
            values_provider=_tag_values,
            command=self._on_tags,
            placeholder="点箭头多选",
            values=["Python", "Go"],
        )
        self.tags.pack(side="left", padx=(8, 0))

        self.tags_value = HintLabel(box, "已选：Python、Go")
        self.tags_value.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 已选中的项再点一次是取消选中，标签不重复；点标签本身就能删掉，\n"
            "# 标签多了横向滚动；没有输入框，点标签区空白也能展开候选。\n"
            "# 标签是浅底白字的按钮样式（同 SecondaryButton），底色比输入框亮一档。\n"
            "\n"
            "# 多选标签\n"
            "tags = TagSelectField(row, values_provider=_tag_values,\n"
            '                      values=["Python", "Go"])\n'
            "\n"
            "# 按选中顺序返回\n"
            "tags.get()\n"
            "\n"
            "# 候选项左侧的细条是内部对象：面板展开后就能拿到，随便改\n"
            'tags.open_menu()\n'
            'tags.row_bar("Python").configure(width=6)\n'
            "\n"
            "# 想持久生效就用参数\n"
            "tags2 = TagSelectField(row, values_provider=_tag_values,\n"
            '                       bar_width=6, bar_color="#888888",\n'
            '                       bar_selected_color="#4c4b98")\n'
            "\n"
            "# 清空\n"
            "tags.clear()",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_tree(self, area: tk.Misc) -> None:
        """层级树：分组点开才显示子项。"""
        box = Card(area, inside_title="层级树")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "分组").pack(side="left", anchor="nw")
        self.tree = TreeSelectField(
            row,
            values_provider=_tree_values,
            command=self._on_tree,
            placeholder="点箭头展开分组",
        )
        self.tree.pack(side="left", padx=(8, 0))

        self.tree_value = HintLabel(box, "已选：（还没选）")
        self.tree_value.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 分组节点本身不能被选中，点它只切换展开 / 收起，右侧箭头图标跟着变；\n"
            "# 子项逐级缩进，只有叶子能选。\n"
            "\n"
            "# 层级树\n"
            "tree = TreeSelectField(row, values_provider=_tree_values)\n"
            "\n"
            "# 分组不可选，只有叶子能选\n"
            'tree.set("C2")\n'
            "\n"
            "# 只能选、不能输入\n"
            "tree2 = TreeSelectField(row, values_provider=_tree_values,\n"
            "                        select_only=True)",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_height(self, area: tk.Misc) -> None:
        """高度对照：同一个高度同时作用到输入框与下拉框，便于逐个高度看边框。"""
        box = Card(area, inside_title="高度对照")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "高度").pack(side="left", anchor="nw")
        self.height_stepper = Stepper(
            row, start=1, to=50, increment=1, value=34, suffix="",
            width=120, command=self._on_height,
        )
        self.height_stepper.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "输入框").pack(side="left", anchor="nw")
        self.height_entry = CTkEntry(row, placeholder="输入框", width=300)
        self.height_entry.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "下拉框").pack(side="left", anchor="nw")
        self.height_drop = DropField(
            row, values=["选项 A", "选项 B", "选项 C"], width=300
        )
        self.height_drop.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 同一高度同时设到输入框和下拉框，逐个高度看底边框是否完整。\n"
            "# 高度范围 1–50，改「高度」步进器即可实时对比。\n"
            "\n"
            "entry = CTkEntry(frame, height=34)\n"
            "drop = DropField(frame, values=[\"A\", \"B\"], height=34)",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 三个下拉：command 只能构造时传，事件类覆写 ----
    def _on_single(self, value: str) -> None:
        """单选下拉选中回调：UI 类里空实现，由事件类覆写。"""

    def _on_option_menu(self, value: str) -> None:
        """CTkOptionMenu 选中回调：UI 类里空实现，由事件类覆写。"""

    def _on_height(self, value: int) -> None:
        """高度步进回调：UI 类里空实现，由事件类改控件高度。"""

    def _on_tags(self, values: list) -> None:
        """多选标签变化回调：UI 类里空实现，由事件类覆写。"""

    def _on_tree(self, value: str) -> None:
        """层级树选中回调：UI 类里空实现，由事件类覆写。"""


class SelectPage(SelectPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """三个下拉的 command 都在构造时传好了，这里只补输入框的实时回显。"""
        self.single.entry.on_key_release(self._on_single_key)
        self.tree.entry.on_key_release(self._on_tree_key)

    def _on_single(self, value: str) -> None:
        """单选：回显选中的值。"""
        self._show(f"单选：{value}")

    def _on_option_menu(self, value: str) -> None:
        """CTkOptionMenu：回显选中的值。"""
        self._show(f"选项菜单：{value}")

    def _on_tagged(self, value: str) -> None:
        """带标签下拉选中：回显值和它的标签。"""
        tags = self.tagged.get_tags(value)
        text = " · ".join(tags) if tags else "无"
        self.tagged_value.configure(text=f"已选：{value}（{text}）")
        self._show(f"带标签：{value}（{text}）")

    def _on_add_tag(self) -> None:
        """给「照片.png」补一行标签，演示 set_tag。"""
        self.tagged.set_tag("照片.png", ["860 KB", "PNG"])
        self.tagged_button.disable()
        self._show("已给 照片.png 补上标签，重新展开就能看到")

    def _on_tags(self, values: list) -> None:
        """多选：同步「已选」行并回显整个列表。"""
        text = "、".join(values) if values else "（空）"
        self.tags_value.configure(text=f"已选：{text}")
        self._show(f"多选：{values}")

    def _on_tree(self, value: str) -> None:
        """层级树选中叶子：回显。"""
        self.tree_value.configure(text=f"已选：{value}")
        self._show(f"层级选中：{value}")

    def _on_locked_single(self, value: str) -> None:
        """只能选择的单选：回显，顺带证明值只能由候选写入。"""
        self.locked_value.configure(text=f"只能选择·单选：{value}")
        self._show(f"只能选择：{value}（输入框改不了）")

    def _on_locked_tree(self, value: str) -> None:
        """只能选择的层级：回显。"""
        self.locked_value.configure(text=f"只能选择·层级：{value}")
        self._show(f"只能选择（层级）：{value}（输入框改不了）")

    def _on_toggle_disabled(self) -> None:
        """切换 Beta 的禁用状态，并更新按钮文字。"""
        if self.disabled_field.is_disabled("Beta"):
            self.disabled_field.enable("Beta")
            self.disabled_button.configure(text="禁用 Beta")
            self._show("已解除 Beta 的禁用")
        else:
            self.disabled_field.disable("Beta")
            self.disabled_button.configure(text="解除 Beta")
            self._show("Beta 已禁用，点它不会有反应")

    def _on_single_key(self, _event: tk.Event) -> None:
        """手动改单选输入框时也回显。"""
        self._show(f"单选输入：{self.single.get() or '（空）'}")

    def _on_tree_key(self, _event: tk.Event) -> None:
        """手动改层级输入框时也回显。"""
        self._show(f"层级输入：{self.tree.get() or '（空）'}")

    def _on_height(self, value: int) -> None:
        """把步进器的高度同时应用到一个输入框和一个下拉框。"""
        height = max(1, int(value))
        self.height_entry.configure(height=height)
        self.height_drop.configure(height=height)
        self._show(f"高度：{height}")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
