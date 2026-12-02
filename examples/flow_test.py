"""流式布局实验：按容器宽度自动换行 + 组件拖动换位置。

单独跑的试验文件，不进示例页侧边栏：

    python examples/basics/flow_test.py

拖卡片可以换位置，拉宽/缩窄窗口会自动重排。想接进自己的页面时，
把 ``FlowBox`` 当成一个普通的 ``CTkFrame`` 用，子组件通过 ``add()`` 放进去。
"""

from __future__ import annotations

import tkinter as tk

import customtkinter as ctk


class FlowBox(ctk.CTkFrame):
    """流式布局容器：子组件从左往右排，一行放满就换行，可拖动换位置。

    参数：
        gap: 组件之间的横纵间距。
        padding: 容器四周留白。
        drag: 是否允许拖动组件（默认开）。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        gap: int = 8,
        padding: int = 12,
        drag: bool = True,
        **kwargs,
    ) -> None:
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        self.gap = gap
        self.padding = padding
        self._drag_enabled = drag
        self._order: list[tk.Misc] = []
        self._drag_item: tk.Misc | None = None
        self._drag_offset = (0, 0)
        self._relayout_job: str | None = None
        self.bind("<Configure>", self._on_configure)

    # ---------- 增删 ----------

    def add(self, widget: tk.Misc) -> None:
        """把一个已经建好的组件放进流式布局。"""
        self._order.append(widget)
        if self._drag_enabled:
            widget.bind("<Button-1>", lambda event, w=widget: self._on_press(event, w), add="+")
            widget.bind("<B1-Motion>", self._on_motion, add="+")
            widget.bind("<ButtonRelease-1>", self._on_release, add="+")
            widget.configure(cursor="hand2")
        self._schedule_relayout()

    def remove(self, widget: tk.Misc) -> None:
        """把一个组件从布局里拿掉并销毁。"""
        if widget in self._order:
            self._order.remove(widget)
        widget.destroy()
        self._schedule_relayout()

    def clear(self) -> None:
        """清空全部组件。"""
        for widget in list(self._order):
            widget.destroy()
        self._order.clear()

    # ---------- 布局 ----------

    def _schedule_relayout(self) -> None:
        if self._relayout_job is None:
            self._relayout_job = self.after_idle(self._relayout)

    def _on_configure(self, _event: tk.Event) -> None:
        self._schedule_relayout()

    def _relayout(self) -> None:
        """按当前宽度把组件从左到右、从上到下摆一遍。

        统一用逻辑像素算位置：CTk 的 ``place`` 会把参数按缩放再换算一次，
        ``winfo_*`` 拿到的却是物理像素，所以宽度要先除以缩放比。
        """
        self._relayout_job = None
        # 先把挂起的尺寸计算跑完，再读尺寸，否则首帧会读到默认值
        self.update_idletasks()
        scale = self._get_widget_scaling()
        width = self.winfo_width() / scale
        if width <= 1:
            return

        x, y, row_height = self.padding, self.padding, 0
        for item in self._order:
            item_width = (
                item.winfo_width() if item.winfo_width() > 1 else item.winfo_reqwidth()
            ) / scale
            item_height = (
                item.winfo_height() if item.winfo_height() > 1 else item.winfo_reqheight()
            ) / scale
            # 这一行放不下了就换下一行（第一个不用换）
            if x > self.padding and x + item_width > width:
                x = self.padding
                y += row_height + self.gap
                row_height = 0
            item.place(x=x, y=y)
            row_height = max(row_height, item_height)
            x += item_width + self.gap

        self.configure(height=y + row_height + self.padding)

    # ---------- 拖动 ----------

    def _on_press(self, event: tk.Event, widget: tk.Misc) -> None:
        if not self._drag_enabled or widget not in self._order:
            return
        self._drag_item = widget
        # 鼠标在组件内部的落点，拖动时保持这个偏移
        self._drag_offset = (event.x, event.y)
        widget.lift()
        # 独占鼠标事件：不抓的话，鼠标一离开卡片就收不到 <B1-Motion>，
        # 卡片会停在松手前的位置，看起来不跟手。
        try:
            widget.grab_set()
        except tk.TclError:
            pass

    def _on_motion(self, event: tk.Event) -> None:
        if self._drag_item is None:
            return
        scale = self._get_widget_scaling()
        x = (event.x_root - self.winfo_rootx() - self._drag_offset[0]) / scale
        y = (event.x_root - self.winfo_rooty() - self._drag_offset[1]) / scale
        self._drag_item.place(x=max(0, x), y=max(0, y))

    def _on_release(self, event: tk.Event) -> None:
        if self._drag_item is None:
            return
        item = self._drag_item
        self._drag_item = None
        try:
            item.grab_release()
        except tk.TclError:
            pass
        pointer_x = event.x_root - self.winfo_rootx()
        pointer_y = event.y_root - self.winfo_rooty()
        if item in self._order:
            self._order.remove(item)
        self._order.insert(self._index_at(pointer_x, pointer_y), item)
        self._relayout()

    def _index_at(self, x: int, y: int) -> int:
        """鼠标落在哪个格子的前半区，就插到那个格子前面。"""
        for index, item in enumerate(self._order):
            item_x, item_y = item.winfo_x(), item.winfo_y()
            if y < item_y + item.winfo_height() / 2 and x < item_x + item.winfo_width() / 2:
                return index
        return len(self._order)


def main() -> None:
    app = ctk.CTk()
    app.geometry("960x620")
    app.title("流式布局实验")

    ctk.CTkLabel(
        app,
        text="拖卡片换位置；拉宽 / 缩窄窗口看自动换行",
        font=("微软雅黑", 13),
        text_color=("#334155", "#cbd5e1"),
    ).pack(anchor="w", padx=16, pady=(14, 0))

    flow = FlowBox(app, gap=10, padding=16)
    flow.pack(fill="both", expand=True, padx=16, pady=14)

    colors = [
        "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b",
        "#ef4444", "#8b5cf6", "#ec4899", "#14b8a6",
    ]
    for index in range(18):
        card = ctk.CTkFrame(flow, fg_color=colors[index % len(colors)], corner_radius=10, width=120, height=72)
        ctk.CTkLabel(
            card,
            text=f"卡片 {index + 1}",
            font=("微软雅黑", 13, "bold"),
            text_color="white",
        ).place(relx=0.5, rely=0.5, anchor="center")
        flow.add(card)

    app.mainloop()


if __name__ == "__main__":
    main()
