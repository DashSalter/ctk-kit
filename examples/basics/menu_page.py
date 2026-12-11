"""菜单页：给任意控件挂右键菜单，回调第一个参数是被点的控件。

菜单是 ``ctk_kit`` 的圆角面板，配色跟随深浅色，不是系统原生 ``tk.Menu``。
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime

from ctk_kit import (
    CTkEntry,
    Card,
    FieldLabel,
    Frame,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    PrimaryButton,
    Scrollable,
    SecondaryButton,
    TextArea,
    attach_edit_menu,
    attach_menu,
    tokens as T,
)
from code_block import code_button

#: 第一张卡片里那个「右键点我」的按钮文字。
MENU_BUTTON_TEXT = "右键点我"

#: 输入框卡片里的示例文字。
INPUT_SAMPLE = "选中几个字再右键，看看哪些项是灰的"

#: 演示增删改时用的菜单项名：原名与改名后的文字。
CUSTOM_LABEL = "插入时间戳"
RENAMED_LABEL = "插入当前时间"


class MenuPageUI(PageBase):
    """菜单页 UI：只建控件，菜单和回调留给 MenuPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "菜单")
        self.header.info.configure(text="右键任意控件")

        self.feedback = HintLabel(self, "右键上面的控件，菜单会出现在鼠标位置")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_attach,
                self._build_inputs,
            ],
        )

    def _build_attach(self, area: tk.Misc) -> None:
        """两种入口：按钮左键点击 + 区域任意位置右键，共用同一套菜单。"""
        box = Card(area, inside_title="右键菜单")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.menu_button = PrimaryButton(row, MENU_BUTTON_TEXT, width=120)
        self.menu_button.pack(side="left")

        self.menu_zone = Frame(box, fg_color=T.COLOR_SOFT, corner_radius=T.RADIUS_SMALL)
        self.menu_zone.pack(fill="x", padx=16, pady=(10, 4))
        Label(
            self.menu_zone,
            "在这个区域任意位置点右键也行",
            text_color=T.COLOR_TEXT_SOFT,
        ).pack(padx=12, pady=12)

        code_button(
            box,
            '# 左键点按钮回显；按钮和下面区域右键都弹同一套菜单。\n'
            '#「复制名称」/「删除」能拿到被右键的控件，区域里则显示区域文字。\n'
            '\n'
            '# 回调第一个参数是被右键的控件。\n'
            '# 第 3 位固定是快捷键，第 4 位固定是图标名，两者互不猜测：\n'
            '#   (文字, 函数, 快捷键, 图标名)\n'
            '# 快捷键和图标都可以省略；图标名见 icons.icon_names()。\n'
            'attach_menu(button, [\n'
            '    ("复制名称", copy_name, "Ctrl+C", "copy"),\n'
            '    ("重命名", rename, "F2", "edit"),\n'
            '    ("删除", delete, "Del", "delete"),\n'
            '    # 子菜单：右侧带箭头，点一下或悬停再弹一级\n'
            '    ("导出", [\n'
            '        ("CSV", export_csv),\n'
            '        # 子菜单里的分隔线\n'
            '        "-",\n'
            '        ("Excel", export_excel),\n'
            '    ], "", "download"),\n'
            '    # 只有文字和回调：不显示快捷键，也不显示图标\n'
            '    ("关于", about),\n'
            '])\n'
            '\n'
            '# 区域里的子控件也要能右键：deep=True\n'
            'attach_menu(zone, items, deep=True)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_inputs(self, area: tk.Misc) -> None:
        """输入框默认菜单：不用手挂，增删改也在同一张卡片里演示。"""
        box = Card(area, inside_title="输入框默认菜单")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "单行").pack(side="left", anchor="nw")
        self.menu_entry = CTkEntry(row)
        self.menu_entry.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.menu_entry.insert(0, INPUT_SAMPLE)

        self.menu_note = TextArea(box, height=96)
        self.menu_note.pack(fill="x", padx=16, pady=(0, 8))
        self.menu_note.set("多行文本区也默认带同一套菜单；只读时复制可用、清空会灰掉。")

        row = box.row(2)
        self.menu_add_btn = SecondaryButton(row, "+ 插入时间戳")
        self.menu_rename_btn = SecondaryButton(row, "改名")
        self.menu_remove_btn = SecondaryButton(row, "删除")
        self.menu_reset_btn = SecondaryButton(row, "恢复默认")
        for index, button in enumerate(
            (self.menu_add_btn, self.menu_rename_btn,
             self.menu_remove_btn, self.menu_reset_btn)
        ):
            button.pack(side="left", padx=(0 if index == 0 else 8, 0))

        code_button(
            box,
            '# 每行输入框都自带复制 / 粘贴 / 剪切 / 清空，不用 attach_menu；\n'
            '# 四个按钮改的是同一个菜单对象。\n'
            '\n'
            'menu = attach_edit_menu(entry)\n'
            '\n'
            '# 往默认四项后面加一项自己的\n'
            'menu.add_command("插入时间戳", stamp)\n'
            '\n'
            '# 恢复默认四项\n'
            'attach_edit_menu(entry, reset=True)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class MenuPage(MenuPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮和事件（菜单在这里挂）。"""
        # attach_menu 返回的 ContextMenu 留着引用，避免被当成垃圾回收
        self.menus = []
        items = [
            ("复制名称", self._copy_name, "Ctrl+C", "copy"),
            ("重命名", self._rename, "", "edit"),
            ("删除", lambda btn: self._delete(btn, "菜单页"), "Del" ),
            (
                "导出",
                [
                    ("CSV", self._export_csv, "Ctrl+E"),
                    "-",
                    ("Excel", self._export_excel),
                ],
                "",
                "download",
            ),
            "-",
            # 第 4 位是图标名，留空就不显示图标
            ("清空回显", self._clear_feedback, "Ctrl+L"),
        ]
        self.menu_button.configure(
            command=lambda: self._echo(f"左键点了「{MENU_BUTTON_TEXT}」")
        )
        self.menus.append(attach_menu(self.menu_button, items))
        self.menus.append(attach_menu(self.menu_zone, items, deep=True))

        self.menu_add_btn.configure(command=self._add_menu_item)
        self.menu_rename_btn.configure(command=self._rename_menu_item)
        self.menu_remove_btn.configure(command=self._remove_menu_item)
        self.menu_reset_btn.configure(command=self._reset_menu)

    @staticmethod
    def _label_of(widget: tk.Misc) -> str:
        """被右键的可能是按钮，也可能是区域里的文字：读不到 text 就显示区域。"""
        try:
            return str(widget.cget("text"))
        except tk.TclError:
            return "区域"

    def _copy_name(self, widget: tk.Misc) -> None:
        """复制被右键控件的文字到剪贴板。"""
        name = self._label_of(widget)
        self.clipboard_clear()
        self.clipboard_append(name)
        self._echo(f"已复制：{name}")

    def _rename(self, widget: tk.Misc) -> None:
        """菜单项只回显来源，不改控件。"""
        self._echo(f"「重命名」来自：{self._label_of(widget)}")

    def _delete(self, widget: tk.Misc, extra: str) -> None:
        """额外参数用 lambda 收住后传进来。"""
        self._echo(f"「删除」来自：{self._label_of(widget)}，附带参数：{extra}")

    def _export_csv(self, widget: tk.Misc) -> None:
        """子菜单项和普通项一样，拿到的第一个参数仍是被右键的控件。"""
        self._echo(f"「导出 CSV」来自：{self._label_of(widget)}")

    def _export_excel(self, widget: tk.Misc) -> None:
        """子菜单里的第二项。"""
        self._echo(f"「导出 Excel」来自：{self._label_of(widget)}")

    def _clear_feedback(self, _widget: tk.Misc = None) -> None:
        """菜单里的自定义项：清空底部回显。"""
        self._echo("右键菜单已关闭，回显已清空")

    # ---- 输入框菜单的增 / 改 / 删 ----
    def _edit_menu(self):
        """输入框上那个默认菜单对象（拿到的始终是同一个）。"""
        return attach_edit_menu(self.menu_entry)

    def _add_menu_item(self) -> None:
        """增：往默认四项后面加一项自己的。"""
        menu = self._edit_menu()
        if menu.has_command(CUSTOM_LABEL) or menu.has_command(RENAMED_LABEL):
            self._echo("菜单里已经有这一项了，右键输入框看看")
            return
        menu.add_separator()
        menu.add_command(CUSTOM_LABEL, self._insert_stamp, shortcut="Ctrl+T", icon="clock")
        self._echo(f"已添加「{CUSTOM_LABEL}」；右键输入框，点它会插入当前时间")

    def _rename_menu_item(self) -> None:
        """改：换掉这一项的文字，回调保持不变。"""
        menu = self._edit_menu()
        if menu.has_command(CUSTOM_LABEL):
            menu.rename_command(CUSTOM_LABEL, RENAMED_LABEL)
            self._echo(f"「{CUSTOM_LABEL}」已改名为「{RENAMED_LABEL}」")
        elif menu.has_command(RENAMED_LABEL):
            menu.rename_command(RENAMED_LABEL, CUSTOM_LABEL)
            self._echo(f"「{RENAMED_LABEL}」已改回「{CUSTOM_LABEL}」")
        else:
            self._echo("菜单里还没有这一项，先点「+ 插入时间戳」")

    def _remove_menu_item(self) -> None:
        """删：按文字把这一项从菜单里去掉。"""
        menu = self._edit_menu()
        for label in (CUSTOM_LABEL, RENAMED_LABEL):
            if menu.has_command(label):
                menu.remove_command(label)
                self._echo(f"已删除「{label}」，右键输入框确认一下")
                return
        self._echo("现在没有可删的自定义项，先点「+ 插入时间戳」")

    def _reset_menu(self) -> None:
        """恢复默认四项：丢掉现在这套重新挂一遍。"""
        attach_edit_menu(self.menu_entry, reset=True)
        self._echo("菜单已恢复成默认的复制 / 粘贴 / 剪切 / 清空")

    def _insert_stamp(self, entry: tk.Misc) -> None:
        """在光标处插入当前时间。"""
        entry.insert("insert", datetime.now().strftime("%H:%M:%S "))
        self._echo(f"已插入时间戳：{entry.get() or '（空）'}")

    def _echo(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
