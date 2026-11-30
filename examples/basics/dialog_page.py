"""对话框页：信息 / 确认 / 输入 / 自定义按钮。

对话框在 :mod:`ctk_kit.dialog`：``alert`` / ``confirm`` / ``prompt`` 三个快捷函数，
以及自己排版用的 ``Dialog``。它们都是阻塞的——关掉窗口才返回。

页面按 examples 的写法拆成「UI 类 + 事件类」：``DialogPageUI`` 只建控件，
``DialogPage`` 构造时自动 ``bind_events()``。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Card,
    DangerButton,
    FieldLabel,
    HintLabel,
    PageBase,
    PageHeader,
    Scrollable,
    SecondaryButton,
)
from ctk_kit.dialog import Alert, Confirm, Dialog, Prompt
from code_block import code_button


class DialogPageUI(PageBase):
    """只建控件；按钮的动作在事件类里绑。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "对话框")
        self.header.info.configure(text="信息 / 确认 / 输入 / 自定义按钮")

        self.feedback = HintLabel(self, "点上面的按钮，结果会回显在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_alerts,
                self._build_confirm,
                self._build_prompt,
                self._build_custom,
            ],
        )

    def _build_alerts(self, area: tk.Misc) -> None:
        """四种级别的信息框，只用来告知结果。"""
        box = Card(area, inside_title="信息对话框")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "级别").pack(side="left", anchor="nw")
        self.info_button = SecondaryButton(row, "信息")
        self.success_button = SecondaryButton(row, "成功")
        self.warn_button = SecondaryButton(row, "警告")
        self.error_button = SecondaryButton(row, "错误")
        for index, button in enumerate(
            (self.info_button, self.success_button, self.warn_button, self.error_button)
        ):
            button.pack(side="left", padx=(0 if index == 0 else 8, 0))

        code_button(
            box,
            '# 只有一个「知道了」，点它、按 Esc 或 Alt+F4 都能关；图标颜色跟着级别走。\n'
            '# 用在保存成功、加载失败、空间不足这类一次性提示\n'
            '\n'
            '# level：info / success / warn / error\n'
            'Alert(self, "保存成功", level="success")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_confirm(self, area: tk.Misc) -> None:
        """确认框：普通确认、危险确认、小圆角。"""
        box = Card(area, inside_title="确认对话框")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "类型").pack(side="left", anchor="nw")
        self.confirm_button = SecondaryButton(row, "普通确认")
        self.danger_button = DangerButton(row, "危险操作")
        self.small_corners_button = SecondaryButton(row, "小圆角")
        self.confirm_button.pack(side="left")
        self.danger_button.pack(side="left", padx=(8, 0))
        self.small_corners_button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 本页弹窗都用系统玻璃（Win11 的 acrylic）；「小圆角」把 DWM 圆角从 2 换成 3。\n'
            '# 用在删除、清空、覆盖这类不可恢复的动作前\n'
            '\n'
            '# 返回 True / False；danger=True 时确定按钮变红\n'
            'ok = Confirm(self, "删除备份？", detail="D:/backup/2026-11-02", danger=True)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_prompt(self, area: tk.Misc) -> None:
        """带输入框的对话框，用来要一个名字或一段短文本。"""
        box = Card(area, inside_title="输入对话框")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "重命名").pack(side="left", anchor="nw")
        self.prompt_button = SecondaryButton(row, "换个名字")
        self.prompt_button.pack(side="left")

        code_button(
            box,
            '# 输入框里按回车等同点确定。\n'
            '# 用在重命名、新建文件夹、输入一段备注\n'
            '\n'
            '# 返回输入内容；取消或 Esc 返回 None\n'
            'name = Prompt(self, "新名字", value="backup-01")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_custom(self, area: tk.Misc) -> None:
        """三个按钮、返回值自己定。"""
        box = Card(area, inside_title="自定义对话框")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "三选一").pack(side="left", anchor="nw")
        self.custom_button = SecondaryButton(row, "合并还是覆盖")
        self.custom_button.pack(side="left")

        code_button(
            box,
            '# 返回被点按钮的第二个值；最后一个按钮是主按钮\n'
            '\n'
            'choice = Dialog(\n'
            '    self, title="怎么处理？", message="合并会保留已有文件。",\n'
            '    buttons=[("取消", None), ("合并", "merge"), ("覆盖", "overwrite")],\n'
            ').show()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class DialogPage(DialogPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """几个按钮挂上回调；对话框本身在回调里现建现用。"""
        self.info_button.configure(command=lambda: self._show_alert("info"))
        self.success_button.configure(command=lambda: self._show_alert("success"))
        self.warn_button.configure(command=lambda: self._show_alert("warn"))
        self.error_button.configure(command=lambda: self._show_alert("error"))
        self.confirm_button.configure(command=lambda: self._show_confirm(False))
        self.danger_button.configure(command=lambda: self._show_confirm(True))
        self.small_corners_button.configure(command=self._show_small_corners)
        self.prompt_button.configure(command=self._show_prompt)
        self.custom_button.configure(command=self._show_custom)

    def _show_alert(self, level: str) -> None:
        """按级别弹一条信息框。"""
        examples = {
            "info": ("小提示", "这是一条普通信息，看完点「知道了」就行。"),
            "success": ("备份完成", "已把 128 个文件打包到 D:/backup/2026-11-02.zip。"),
            "warn": ("空间不足", "目标磁盘只剩 1.2 GB，建议先清理再继续。"),
            "error": ("写入失败", "无法写入 D:/backup：权限被拒绝。"),
        }
        title, message = examples[level]
        Alert(self, message, title=title, level=level)
        self._show(f"信息框（{level}）已关闭")

    def _show_confirm(self, danger: bool) -> None:
        """普通确认 / 危险确认。"""
        if danger:
            ok = Confirm(
                self,
                "删除这份备份？",
                title="删除备份",
                detail="路径：D:/backup/2026-11-02",
                level="warn",
                ok="删除",
                danger=True,
            )
        else:
            ok = Confirm(
                self,
                "现在开始同步吗？",
                title="开始同步",
                detail="本次大约需要 2 分钟",
                level="info",
            )
        self._show("确认结果：确定" if ok else "确认结果：取消")

    def _show_small_corners(self) -> None:
        """同一块确认框，只把窗口圆角换成 DWMWCP_ROUNDSMALL（3）。"""
        choice = Dialog(
            self,
            title="小圆角确认",
            message="这个弹窗把 DWM 圆角设成 3（小圆），默认是 2（圆）。",
            level="warn",
            detail="corners=3",
            buttons=[("取消", False), ("确定", True)],
            corners=3,
        ).show()
        self._show(f"小圆角弹窗：{'确定' if choice else '取消'}")

    def _show_prompt(self) -> None:
        """带输入框的弹窗；取消返回 None。"""
        name = Prompt(
            self,
            "给这份备份起个名字，之后在列表里按这个名字找。",
            title="重命名备份",
            value="backup-2026-11-02",
        )
        if name is None:
            self._show("输入框：已取消")
        else:
            self._show(f"输入框：{name or '（空字符串）'}")

    def _show_custom(self) -> None:
        """三个按钮的自定义对话框。"""
        result = Dialog(
            self,
            title="这份备份怎么处理？",
            message="合并会保留已有文件，覆盖会先清空再写入。",
            level="info",
            buttons=[("取消", None), ("合并", "merge"), ("覆盖", "overwrite")],
        ).show()
        if result is None:
            self._show("自定义弹窗：已取消")
        else:
            self._show(f"自定义弹窗：{result}")

    def _show(self, text: str) -> None:
        """把结果写回底部回显条。"""
        self.feedback.configure(text=text)
