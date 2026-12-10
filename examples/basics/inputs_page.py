"""输入页：文本框、文件与文件夹选择、拖入取路径、大文本区。

能后配的 command 在 ``bind_events`` 挂；构造时才收回调的控件由事件类覆写钩子。
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from pathlib import Path
from typing import Any

from ctk_kit import (
    Card,
    CompoundEntry,
    DropZone,
    FieldLabel,
    CTkEntry,
    HintLabel,
    PageBase,
    PageHeader,
    PasswordEntry,
    PathField,
    Scrollable,
    SearchBox,
    Spinner,
    Stepper,
    TextArea,
    attach_edit_menu,
    has_dnd,
    tokens as T,
)
from code_block import code_button

#: 只读日志的预设内容。
SAMPLE_LOG = "22:00  已连接\n22:01  同步 12 条记录\n22:02  完成，用时 1.4s"

#: 输入框右键菜单卡片里的示例文字。
MENU_SAMPLE = "选中几个字再右键，试试剪切和复制"


class InputsPageUI(PageBase):
    """输入页 UI：只建控件，事件留给 InputsPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "输入")
        self.header.info.configure(
            text="文本框 / 文件与文件夹 / 拖入 / 大文本 / 搜索"
        )

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "改任意输入，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_entries,
                self._build_password,
                self._build_search,
                self._build_compound,
                self._build_spinner,
                self._build_edit_menu,
                self._build_paths,
                self._build_drop,
                self._build_text,
            ],
        )

    def _build_entries(self, area: tk.Misc) -> None:
        """表单输入：普通、密码。"""
        box = Card(area, inside_title="输入框")
        box.pack(fill="x", pady=15)

        text_row = box.row(1, fill="x", padx=16, pady=(14, 14))
        FieldLabel(text_row, "账号").pack(side="left", anchor="nw")
        text_entry = CTkEntry(
            text_row, placeholder="输入账号", corner_radius=7,
            width=400,
        )
        text_entry.pack(side="left", padx=(8, 0))

        text_entry = CTkEntry(
            box.row(3, fill="x", padx=16, pady=(14, 14)), placeholder="输入账号1", corner_radius=7,
            width=400,height=32
        )
        text_entry.pack(side="left", padx=(8, 0))

        text_entry = CTkEntry(
            box.row(4, fill="x", padx=16, pady=(14, 14)), placeholder="输入账号2", corner_radius=7,
            width=400,height=41
        )
        text_entry.pack(side="left", padx=(8, 0))

        pwd_row = box.row(2, fill="x", padx=16, pady=(0, 14))
        FieldLabel(pwd_row, "密码").pack(side="left", anchor="nw")
        pwd_entry = CTkEntry(
            pwd_row, placeholder="输入密码", password=True, width=200,
        )
        pwd_entry.pack(side="left", padx=(8, 0))

        self.entries = [("普通文本", text_entry), ("密码", pwd_entry)]

        code_button(
            box,
            "# 带 placeholder 时 cget('show') 读不到状态；每行输入框都默认带右键菜单，\n"
            "# 下一张卡片演示怎么扩展。\n"
            "\n"
            '# 普通文本输入；height 默认 32，紧凑 28、宽松 48，不传就用默认值\n'
            'CTkEntry(frame, placeholder="请输入名称")\n'
            "\n"
            "# 密码输入，内容显示为圆点\n"
            'CTkEntry(frame, password=True)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_password(self, area: tk.Misc) -> None:
        """密码框：带眼睛的圆点，其他变体写在代码里。"""
        box = Card(area, inside_title="密码框")
        box.pack(fill="x", pady=15)

        self.passwords: list[tuple[str, PasswordEntry]] = []
        row = box.row(1, fill="x", padx=16, pady=(14, 14))
        FieldLabel(row, "带眼睛", width=72).pack(side="left", anchor="nw")
        entry = PasswordEntry(row, placeholder="输入后点右侧眼睛看明文", width=300)
        entry.pack(side="left", padx=(8, 0))
        self.passwords.append(("带眼睛", entry))

        code_button(
            box,
            "# 密码框：右侧眼睛在圆点 / 明文之间切换，get() 读到的永远是明文。\n"
            "\n"
            "# 变体（本页只演示默认形态）：\n"
            "#   PasswordEntry(frame, eye=False)              不带眼睛\n"
            "#   PasswordEntry(frame, dot_size=18)            圆点大一号\n"
            "#   PasswordEntry(frame, dot_gap=False)          圆点紧贴着\n"
            "#   PasswordEntry(frame, dot_color=T.COLOR_DANGER)  红点\n"
            '#   PasswordEntry(frame, mask="*")               星号\n'
            "\n"
            'pwd = PasswordEntry(frame, placeholder="密码")\n'
            "pwd.get()                # 读到的永远是明文\n"
            "pwd.toggle_reveal()      # 程序里也能切显示 / 隐藏\n"
            "pwd.is_revealed()",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_search(self, area: tk.Misc) -> None:
        """搜索框：输入停顿后回调，回车立即触发。"""
        box = Card(area, inside_title="搜索框")
        box.pack(fill="x", pady=15)

        self.search = SearchBox(box, placeholder="搜索输入…", width=300)
        self.search.pack(side="left", padx=16, pady=(14, 14))

        code_button(
            box,
            "# 输入停顿后才回调；回车立即触发，清空也会回调一次。\n"
            "\n"
            'SearchBox(frame, placeholder="搜索输入…", command=on_search)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_compound(self, area: tk.Misc) -> None:
        """前后缀固定：网址前缀、邮箱后缀。"""
        box = Card(area, inside_title="前后缀输入")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "网址").pack(side="left", anchor="nw")
        self.site_entry = CompoundEntry(
            row, prefix="https://", placeholder="example.com", width=300
        )
        self.site_entry.pack(side="left",  padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "邮箱").pack(side="left", anchor="nw")
        self.mail_entry = CompoundEntry(
            row, suffix="@qq.com", placeholder="输入 QQ 号", width=300
        )
        self.mail_entry.pack(side="left",  padx=(8, 0))

        code_button(
            box,
            "# get() 只返回中间输入；get_full_value() 才拼上前缀 / 后缀；\n"
            "# 点固定文字也能激活输入框。\n"
            "\n"
            "# 网址前缀\n"
            'url = CompoundEntry(frame, prefix="https://", placeholder="域名")\n'
            "\n"
            "# 连前缀一起取值；get() 只拿中间输入\n"
            "url.get_full_value()",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_spinner(self, area: tk.Misc) -> None:
        """步进输入：数字范围、一组文字、紧凑步进器；小数写法放注释。"""
        box = Card(area, inside_title="步进输入")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "数量").pack(side="left", anchor="nw")
        self.spinner = Spinner(
            row, start=1, to=10, increment=1, value=1,
            width=300, command=self._on_spinner,
        )
        self.spinner.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "备选").pack(side="left", anchor="nw")
        self.size_spinner = Spinner(
            row, values=["小", "中", "大"], value="中",
            width=300, command=self._on_spinner,
        )
        self.size_spinner.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "紧凑").pack(side="left", anchor="nw")
        self.stepper = Stepper(
            row, values=["50%", "70%", "100%"], value="70%",
            width=300, command=self._on_spinner,
        )
        self.stepper.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 点右侧上 / 下三角加减一步，也可以直接改数字后回车；数字模式到边界停住，\n"
            "# 备选模式停在首尾；「紧凑」那种点中间能展开候选。\n"
            "\n"
            "# 数字范围；想要小数：start=0.0, increment=0.5，结果就是 float\n"
            "Spinner(frame, start=1, to=10, increment=1, value=1)\n"
            "\n"
            "# 一组文字\n"
            'Spinner(frame, values=["小", "中", "大"], value="中")\n'
            "\n"
            "# 紧凑步进器，点中间能展开候选\n"
            'Stepper(frame, values=["50%", "70%", "100%"], value="70%")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_edit_menu(self, area: tk.Misc) -> None:
        """输入框右键菜单：默认、自定义、关闭三种形态。"""
        box = Card(area, inside_title="输入框右键菜单")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "默认").pack(side="left", anchor="nw")
        self.menu_entry = CTkEntry(row, width=300)
        self.menu_entry.pack(side="left",  padx=(8, 0))
        self.menu_entry.insert(0, MENU_SAMPLE)

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "自定义").pack(side="left", anchor="nw")
        self.custom_entry = CTkEntry(row, width=300)
        self.custom_entry.pack(side="left",  padx=(8, 0))
        self.custom_entry.insert(0, "右键：默认四项 + 插入时间戳")
        # UI 类先挂上默认四项，再补一项自己的；菜单对象可以反复拿
        menu = attach_edit_menu(self.custom_entry)
        menu.add_separator()
        menu.add_command("插入时间戳", self._insert_stamp)

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "关闭").pack(side="left", anchor="nw")
        self.plain_entry = CTkEntry(row, menu=False, width=300)
        self.plain_entry.pack(side="left",  padx=(8, 0))
        self.plain_entry.insert(0, "menu=False，右键没有菜单")

        code_button(
            box,
            "# 默认项跟着状态走：没选中时剪切 / 复制灰掉，剪贴板空时粘贴灰掉，\n"
            "# 框空时清空灰掉；TextArea 里的输入框同样默认带上。\n"
            "\n"
            "# 关掉右键菜单\n"
            "CTkEntry(row, menu=False)\n"
            "\n"
            "# 只用自己的项\n"
            'CTkEntry(row, menu=[("插入时间戳", stamp)])\n'
            "\n"
            "# 默认四项，可继续追加\n"
            "menu = attach_edit_menu(entry)",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_paths(self, area: tk.Misc) -> None:
        """文件与文件夹选择：同一个 PathField，两种 mode。"""
        box = Card(area, inside_title="文件 / 文件夹选择")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "文件").pack(side="left", anchor="nw")
        self.file_field = PathField(
            row,
            mode="file",
            placeholder="点右侧文件图标选文件，或把文件拖进来",
            width=300,
        )
        self.file_field.pack(side="left",  padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "文件夹").pack(side="left", anchor="nw")
        self.dir_field = PathField(
            row,
            mode="folder",
            placeholder="点右侧文件夹图标选目录，或把文件夹拖进来",
            width=300,
        )
        self.dir_field.pack(side="left",  padx=(8, 0))

        code_button(
            box,
            '# PathField(mode="file") 调 askopenfilename，mode="folder" 调 askdirectory；\n'
            "# 右侧图标在输入框内，点它等于浏览；也可以直接把文件或文件夹拖到输入框上。\n"
            "\n"
            "# 选文件；get() 空字符串表示没选\n"
            'PathField(frame, mode="file").get()\n'
            "\n"
            "# 选文件夹，走 askdirectory\n"
            'PathField(frame, mode="folder")\n'
            "\n"
            "# 过滤文件类型（只在 mode=\"file\" 时生效）：\n"
            'PathField(frame, mode="file", filetypes=[\n'
            '    ("图片", "*.png *.jpg *.jpeg"), ("所有文件", "*.*")\n'
            "])",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_drop(self, area: tk.Misc) -> None:
        """拖入取路径：DropZone 收到路径后写进上面那行。"""
        box = Card(area, inside_title="拖入取路径")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "结果").pack(side="left", anchor="nw")
        self.dropped = CTkEntry(
            row, placeholder="拖进来的文件或文件夹路径会出现在这里", width=300
        )
        self.dropped.pack(side="left", padx=(8, 0))

        self.zone = DropZone(
            box,
            self._on_drop,
            text="把文件或文件夹拖到这里",
            hint="松手就把路径写进上面那行",
            height=96,
        )
        self.zone.pack(fill="x", padx=16, pady=(0, 14))

        note = (
            "不用点按钮：文件、文件夹都能直接拖进来；拖放由可选依赖 tkinterdnd2 提供"
            if has_dnd()
            else '当前没装 tkinterdnd2，拖放不可用：pip install "ctk-kit[dnd]"'
        )
        code_button(
            box,
            f"# {note}\n"
            "\n"
            "# 拖到这一块，松手回调 on_path\n"
            'zone = DropZone(frame, on_path, text="把文件拖到这里")\n'
            "\n"
            "# mode 可选 file / folder / any\n"
            'DropZone(frame, on_path, mode="file")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_text(self, area: tk.Misc) -> None:
        """大文本：可编辑备注 + 只读日志。"""
        box = Card(area, inside_title="大文本")
        box.pack(fill="x", pady=15)

        self.note = TextArea(
            box,
            placeholder="写备注、粘贴日志、贴长文本…",
            height=120,
            on_change=self._on_note,
        )
        self.note.pack(fill="x", padx=16, pady=(14, 8))

        row = box.row(1, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "只读日志", width=72).pack(side="left")

        self.log = TextArea(
            box, height=96, readonly=True, show_counter=False, bg_color=T.COLOR_CARD
        )
        self.log.set(SAMPLE_LOG)
        self.log.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            "# 只读日志的预设内容不可编辑、可选中复制；readonly=True 时内部 state=disabled，\n"
            "# set() 仍可写入，set_readonly() 可随时切换。\n"
            "\n"
            "# 可编辑备注\n"
            'TextArea(frame, placeholder="写备注、贴日志…", height=120)\n'
            "\n"
            "# 只读日志\n"
            "TextArea(frame, readonly=True, show_counter=False)\n"
            "\n"
            "# 取值 / 写入 / 清空\n"
            'note.get(); note.set("多行文本"); note.clear()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 只在构造时接收回调的控件：事件类覆写 ----
    def _on_drop(self, path: str) -> None:
        """DropZone 拖入回调：UI 类里空实现，由事件类覆写。"""

    def _insert_stamp(self, entry: object) -> None:
        """「插入时间戳」菜单项：UI 类里空实现，由事件类覆写。"""

    def _on_spinner(self, value: object) -> None:
        """Spinner 步进回调：UI 类里空实现，由事件类覆写。"""

    def _on_note(self, text: str) -> None:
        """备注 TextArea 的内容变化回调：UI 类里空实现，由事件类覆写。"""


class InputsPage(InputsPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """注册输入、路径选择与拖入的事件。"""
        for name, entry in self.entries:
            entry.bind(
                "<KeyRelease>",
                lambda _event, n=name, w=entry: self._show(
                    f"{n}：{w.get() or '（空）'}"
                ),
            )

        for name, entry in self.passwords:
            entry.entry.bind(
                "<KeyRelease>",
                lambda _event, n=name, w=entry: self._show(
                    f"{n}：{w.get() or '（空）'}"
                    + ("（明文）" if w.is_revealed() else "")
                ),
            )

        self._bind_path("文件", self.file_field)
        self._bind_path("文件夹", self.dir_field)
        for name, entry in (("网址", self.site_entry), ("邮箱", self.mail_entry)):
            entry.entry.bind(
                "<KeyRelease>",
                lambda _event, n=name, w=entry: self._show(
                    f"{n}：{w.get_full_value()}" if w.get() else f"{n}：（空）"
                ),
            )
        # 菜单挂上之后还能继续追加：这里演示「创建后再补一项」
        attach_edit_menu(self.custom_entry).add_command(
            "全部选中", lambda: self.custom_entry.select_range(0, "end")
        )

        self.search.configure(command=self._on_search)

    def _bind_path(self, name: str, field: PathField) -> None:
        """路径字段：浏览图标与输入框改动都回显到页面底部。"""
        field.button.set_command(lambda: self._browse(name, field))
        for sequence in ("<KeyRelease>", "<FocusOut>"):
            field.entry.bind(
                sequence,
                lambda _event, n=name, f=field: self._show(
                    f"{n}：{f.get() or '（空）'}"
                ),
                add="+",
            )

    def _browse(self, name: str, field: PathField) -> None:
        """弹系统对话框；取消时 PathField 不会改原值。"""
        picked = field.browse()
        if not picked:
            self._show(f"{name}：取消了选择")
            return
        self._show(f"{name}：{picked}")

    def _on_drop(self, path: str) -> None:
        """把拖进来的路径写进结果行，并说明是文件还是文件夹。"""
        self.dropped.delete(0, "end")
        self.dropped.insert(0, path)
        self._show(f"拖入{self._kind(path)}：{path}")

    def _on_note(self, text: str) -> None:
        """备注文本区每改一次就报一次字数。"""
        self._show(f"备注当前 {len(text)} 字")

    def _on_spinner(self, value: Any) -> None:
        """步进输入：回显当前值。"""
        self._show(f"步进：{value}")

    def _on_search(self, text: str) -> None:
        """搜索框防抖结束 / 回车 / 清空。"""
        self._show(f"搜索「{text}」" if text else "搜索框清空了")

    def _insert_stamp(self, entry: Any) -> None:
        """在光标处插入当前时间；这是「自定义菜单项」的演示。"""
        entry.insert("insert", datetime.now().strftime("%H:%M:%S "))
        self._show(f"已插入时间戳：{entry.get() or '（空）'}")

    @staticmethod
    def _kind(path: str) -> str:
        """拖入的路径是文件夹还是文件。"""
        try:
            return "文件夹" if Path(path).is_dir() else "文件"
        except OSError:
            return "路径"

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
