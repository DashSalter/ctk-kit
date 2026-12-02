"""组件创建 / 布局绘制速度测试：点运行，逐个组件测「创建」与「布局+绘制」两段耗时。

单独运行：``python examples/basics/benchmark_page.py``

数量由一个输入框决定（默认 100），结果实时写进下面的表格。每格是「单个控件分摊的毫秒数」：
- **创建**：``widget = 控件(master)`` 的构造耗时
- **布局+绘制**：全部 ``pack`` 后 ``update_idletasks()`` 的耗时
- **合计** = 创建 + 布局绘制

覆盖 ``ctk_kit`` 全部能独立摆到界面上的控件；弹层/对话框（Alert、Confirm、
Prompt、Dialog、ColorDialog、Notifier、ContextMenu、Popover、Tooltip、Wizard）
需要交互，建起来会阻塞，不纳入。全部测完后按「合计」从慢到快排序。
"""
from __future__ import annotations

import platform
import sys
import time
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ctk_kit as kit
from ctk_kit import tokens as T

DEFAULT_COUNT = 10
MAX_COUNT = 2000
Factory = Callable[[object], object]


def _blueprints() -> list[tuple[str, Factory]]:
    """(名称, 工厂) —— 列表顺序就是测试顺序，覆盖全部可独立摆到界面上的控件。"""
    return [
        # —— 文字 / 标签 ——
        ("CTkLabel", lambda m: kit.CTkLabel(m, text="Label")),
        ("Label", lambda m: kit.Label(m, "文本")),
        ("FieldLabel", lambda m: kit.FieldLabel(m, "标签")),
        ("HintLabel", lambda m: kit.HintLabel(m, "提示")),
        ("SectionTitle", lambda m: kit.SectionTitle(m, "标题")),
        ("PageHeader", lambda m: kit.PageHeader(m, "页面")),
        ("Badge", lambda m: kit.Badge(m, "徽章")),
        ("Tag", lambda m: kit.Tag(m, "标签")),
        ("Avatar", lambda m: kit.Avatar(m)),
        # —— 按钮 ——
        ("PrimaryButton", lambda m: kit.PrimaryButton(m, "按钮")),
        ("SecondaryButton", lambda m: kit.SecondaryButton(m, "按钮")),
        ("DangerButton", lambda m: kit.DangerButton(m, "按钮")),
        ("OutlineButton", lambda m: kit.OutlineButton(m, "按钮")),
        ("SoftButton", lambda m: kit.SoftButton(m, "按钮")),
        ("FlatButton", lambda m: kit.FlatButton(m, "按钮")),
        ("LinkButton", lambda m: kit.LinkButton(m, "链接")),
        ("IconButton", lambda m: kit.IconButton(m, "heart")),
        ("CTkButton", lambda m: kit.CTkButton(m)),
        # —— 输入 ——
        ("CTkEntry", lambda m: kit.CTkEntry(m)),
        ("FormEntry", lambda m: kit.FormEntry(m)),
        ("ToolbarEntry", lambda m: kit.ToolbarEntry(m, "搜索")),
        ("CompoundEntry", lambda m: kit.CompoundEntry(m)),
        ("PasswordEntry", lambda m: kit.PasswordEntry(m)),
        ("SearchBox", lambda m: kit.SearchBox(m)),
        ("TextArea", lambda m: kit.TextArea(m)),
        ("CTkTextbox", lambda m: kit.CTkTextbox(m)),
        ("PathField", lambda m: kit.PathField(m)),
        ("DropZone", lambda m: kit.DropZone(m, on_path=lambda path: None)),
        # —— 勾选 / 开关 / 单选 ——
        ("Checkbox", lambda m: kit.Checkbox(m, "勾选")),
        ("Check", lambda m: kit.Check(m, "勾选")),
        ("Switch", lambda m: kit.Switch(m)),
        ("Radio", lambda m: kit.Radio(m, "选项")),
        ("RadioGroup", lambda m: kit.RadioGroup(m, ["A", "B"])),
        ("CTkCheckBox", lambda m: kit.CTkCheckBox(m)),
        ("CTkRadioButton", lambda m: kit.CTkRadioButton(m)),
        ("CTkSwitch", lambda m: kit.CTkSwitch(m)),
        # —— 分段 / 下拉 ——
        ("Segmented", lambda m: kit.Segmented(m, values=["A", "B", "C"])),
        ("SideGroup", lambda m: kit.SideGroup(m, ["A", "B"])),
        ("CTkSegmentedButton", lambda m: kit.CTkSegmentedButton(m)),
        ("DropField", lambda m: kit.DropField(m, values=["A", "B"])),
        ("CTkOptionMenu", lambda m: kit.CTkOptionMenu(m)),
        ("CTkComboBox", lambda m: kit.CTkComboBox(m)),
        ("TagSelectField", lambda m: kit.TagSelectField(m, values_provider=lambda: ["A", "B"])),
        ("TreeSelectField", lambda m: kit.TreeSelectField(m, values_provider=lambda: ["A", "B"])),
        # —— 滑块 / 进度 ——
        ("Slider", lambda m: kit.Slider(m)),
        ("RangeSlider", lambda m: kit.RangeSlider(m)),
        ("SeekBar", lambda m: kit.SeekBar(m)),
        ("CTkSlider", lambda m: kit.CTkSlider(m)),
        ("ProgressBar", lambda m: kit.ProgressBar(m)),
        ("Progress", lambda m: kit.Progress(m)),
        ("RingProgress", lambda m: kit.RingProgress(m)),
        ("CTkProgressBar", lambda m: kit.CTkProgressBar(m)),
        ("Spinner", lambda m: kit.Spinner(m)),
        ("Stepper", lambda m: kit.Stepper(m)),
        # —— 日期时间 ——
        ("Calendar", lambda m: kit.Calendar(m)),
        ("DatePicker", lambda m: kit.DatePicker(m)),
        ("TimeField", lambda m: kit.TimeField(m)),
        ("TimePicker", lambda m: kit.TimePicker(m)),
        # —— 数据展示 ——
        ("Card", lambda m: kit.Card(m, inside_title="卡片")),
        ("Table", lambda m: kit.Table(m, columns=[("名称", 120), ("数量", 80)])),
        ("CrudTable", lambda m: kit.CrudTable(m, columns=[("名称", 120), ("数量", 80)])),
        ("TreeView", lambda m: kit.TreeView(m)),
        ("Timeline", lambda m: kit.Timeline(m)),
        ("Steps", lambda m: kit.Steps(m)),
        ("Tabs", lambda m: kit.Tabs(m)),
        ("Collapsible", lambda m: kit.Collapsible(m)),
        ("Accordion", lambda m: kit.Accordion(m)),
        ("AccordionItem", lambda m: kit.AccordionItem(m, title="标题")),
        ("CodePanel", lambda m: kit.CodePanel(m, code="print(1)")),
        ("Breadcrumb", lambda m: kit.Breadcrumb(m)),
        ("Pagination", lambda m: kit.Pagination(m, total=100)),
        ("SidebarNav", lambda m: kit.SidebarNav(m, title="x", pages={"首页": lambda page: kit.CTkLabel(page, text="x")})),
        ("Splitter", lambda m: kit.Splitter(m)),
        ("Scrollable", lambda m: kit.Scrollable(m)),
        ("Frame", lambda m: kit.Frame(m)),
        ("Row", lambda m: kit.Row(m)),
        ("CTkFrame", lambda m: kit.CTkFrame(m)),
        ("CTkScrollableFrame", lambda m: kit.CTkScrollableFrame(m)),
        ("ImageViewer", lambda m: kit.ImageViewer(m)),
        ("Skeleton", lambda m: kit.Skeleton(m)),
        ("LoadingOverlay", lambda m: kit.LoadingOverlay(m)),
        ("StatusBar", lambda m: kit.StatusBar(m)),
        ("ColorPicker", lambda m: kit.ColorPicker(m)),
        ("LazyList", lambda m: kit.LazyList(m, render_card=lambda row: kit.CTkLabel(m, text="x"))),
        # —— 图表 ——
        ("LineChart", lambda m: kit.LineChart(m)),
        ("BarChart", lambda m: kit.BarChart(m)),
        ("PieChart", lambda m: kit.PieChart(m)),
        ("RadarChart", lambda m: kit.RadarChart(m)),
        ("ScatterChart", lambda m: kit.ScatterChart(m)),
    ]


#: 组件英文名 → 中文名，表格里多显示一列，方便对照。
_DISPLAY_NAMES: dict[str, str] = {
    # 标签
    "CTkLabel": "基础标签",
    "Label": "标签",
    "FieldLabel": "字段标签",
    "HintLabel": "提示标签",
    "SectionTitle": "分区标题",
    "PageHeader": "页面标题",
    "Badge": "徽章",
    "Tag": "标签块",
    "Avatar": "头像",
    # 按钮
    "PrimaryButton": "主按钮",
    "SecondaryButton": "次按钮",
    "DangerButton": "危险按钮",
    "OutlineButton": "描边按钮",
    "SoftButton": "柔和按钮",
    "FlatButton": "扁平按钮",
    "LinkButton": "文字链接",
    "IconButton": "图标按钮",
    "CTkButton": "基础按钮",
    # 输入
    "CTkEntry": "输入框",
    "FormEntry": "表单输入框",
    "ToolbarEntry": "工具栏输入框",
    "CompoundEntry": "前后缀输入框",
    "PasswordEntry": "密码框",
    "SearchBox": "搜索框",
    "TextArea": "多行文本",
    "CTkTextbox": "基础文本框",
    "PathField": "路径选择",
    "DropZone": "拖放区",
    # 勾选 / 开关 / 单选
    "Checkbox": "复选框",
    "Check": "单复选框",
    "Switch": "开关",
    "Radio": "单选按钮",
    "RadioGroup": "单选组",
    "CTkCheckBox": "基础复选框",
    "CTkRadioButton": "基础单选",
    "CTkSwitch": "基础开关",
    # 分段 / 下拉
    "Segmented": "分段按钮",
    "SideGroup": "侧边按钮组",
    "CTkSegmentedButton": "基础分段",
    "DropField": "下拉选择",
    "CTkOptionMenu": "基础选项菜单",
    "CTkComboBox": "基础组合框",
    "TagSelectField": "标签多选",
    "TreeSelectField": "树形多选",
    # 滑块 / 进度
    "Slider": "滑块",
    "RangeSlider": "范围滑块",
    "SeekBar": "进度滑条",
    "CTkSlider": "基础滑块",
    "ProgressBar": "进度条",
    "Progress": "进度指示",
    "RingProgress": "环形进度",
    "CTkProgressBar": "基础进度条",
    "Spinner": "加载转圈",
    "Stepper": "步进器",
    # 日期时间
    "Calendar": "日历",
    "DatePicker": "日期选择",
    "TimeField": "时间输入",
    "TimePicker": "时间选择",
    # 数据展示
    "Card": "卡片",
    "Table": "表格",
    "CrudTable": "增删改表格",
    "TreeView": "树形视图",
    "Timeline": "时间线",
    "Steps": "步骤条",
    "Tabs": "标签页",
    "Collapsible": "折叠面板",
    "Accordion": "手风琴",
    "AccordionItem": "手风琴项",
    "CodePanel": "代码面板",
    "Breadcrumb": "面包屑",
    "Pagination": "分页",
    "SidebarNav": "侧边导航",
    "Splitter": "分隔面板",
    "Scrollable": "可滚动容器",
    "Frame": "容器",
    "Row": "行容器",
    "CTkFrame": "基础容器",
    "CTkScrollableFrame": "基础滚动容器",
    "ImageViewer": "图片查看",
    "Skeleton": "骨架屏",
    "LoadingOverlay": "加载遮罩",
    "StatusBar": "状态栏",
    "ColorPicker": "颜色选择",
    "LazyList": "懒加载列表",
    # 图表
    "LineChart": "折线图",
    "BarChart": "柱状图",
    "PieChart": "饼图",
    "RadarChart": "雷达图",
    "ScatterChart": "散点图",
}


class BenchmarkApp(kit.App):
    def __init__(self) -> None:
        super().__init__(size=(1000, 820))
        self.title("组件创建 / 布局绘制速度测试")

        self._blueprint = _blueprints()
        self._names = [name for name, _factory in self._blueprint]
        self._queue: list[tuple[str, Factory]] = []
        self._results: dict[str, tuple[float, float]] = {}
        self._done = 0
        self._total = len(self._blueprint)
        self._count = DEFAULT_COUNT

        self._build()

    # ------------------------------------------------------------------ 界面
    def _build(self) -> None:


        toolbar = kit.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=24, pady=(4, 6))

        kit.PageHeader(toolbar, "组件创建 / 布局绘制速度测试")

        kit.CTkLabel(toolbar, text="数量", font=T.FONT_SMALL, text_color=T.COLOR_MUTED).pack(
            side="left"
        )
        self._count_entry = kit.CTkEntry(toolbar, width=90, placeholder="100")
        self._count_entry.set(str(DEFAULT_COUNT))
        self._count_entry.pack(side="left", padx=(6, 12))
        self._run_button = kit.SecondaryButton(toolbar, "开始测试", command=self._run)
        self._run_button.pack(side="left")
        self._status = kit.CTkLabel(
            toolbar,
            text="输入数量后点「开始测试」；每测完一个组件，表格里更新一行。",
            font=T.FONT_SMALL,
            text_color=T.COLOR_MUTED,
        )
        self._status.pack(side="left", padx=(12, 0))

        info = f"Python {platform.python_version()} · {self._total} 个组件 · 结果实时写入表格"
        kit.HintLabel(self, info).pack(fill="x", padx=24, pady=(0, 6))
        # CrudTable
        self._table = kit.Table(
            self,
            columns=[
                ("组件", 130, "w"),
                ("中文名", 90, "w"),
                ("创建 ms/个", 110, "center"),
                ("布局+绘制 ms/个", 130, "center"),
                ("合计 ms/个", 110, "center"),
                ("总耗时 s", 120, "center"),
            ],
            row_height=32,
            header_height=32,
            max_visible_rows=14,
            striped=False,
            empty_text="点「开始测试」后出现结果",
        )
        self._table.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # 测试控件宿主：放到窗口外，测的时候不会闪在界面上
        self._sandbox = kit.CTkFrame(self, fg_color=T.COLOR_BG, width=500, height=300)
        self._sandbox.place(x=-4000, y=-4000)

        self._refresh()

    def _refresh(self, ordered: bool = False) -> None:
        names = list(self._names)
        if ordered:
            names.sort(key=lambda name: -self._total_ms(name))
        rows = []
        for name in names:
            if name in self._results:
                create, layout = self._results[name]
                rows.append(
                    {
                        "组件": name,
                        "中文名": _DISPLAY_NAMES.get(name, "—"),
                        "创建 ms/个": f"{create:.2f}",
                        "布局+绘制 ms/个": f"{layout:.2f}",
                        "合计 ms/个": f"{create + layout:.2f}",
                        "总耗时 s": f"{(create + layout) * self._count / 1000:.2f}",
                    }
                )
            else:
                rows.append(
                    {
                        "组件": name,
                        "中文名": _DISPLAY_NAMES.get(name, "—"),
                        "创建 ms/个": "—",
                        "布局+绘制 ms/个": "—",
                        "合计 ms/个": "—",
                        "总耗时 s": "—",
                    }
                )
        self._table.set_rows(rows)

    def _total_ms(self, name: str) -> float:
        """该组件的合计单次耗时（ms/个），用于排序。"""
        result = self._results.get(name)
        if not result:
            return 0.0
        return result[0] + result[1]

    # ------------------------------------------------------------------ 测试
    def _run(self) -> None:
        if self._queue:
            return
        try:
            count = int(self._count_entry.get().strip() or DEFAULT_COUNT)
        except ValueError:
            self._status.configure(text="数量必须是整数")
            return
        if count < 1 or count > MAX_COUNT:
            self._status.configure(text=f"数量要在 1 到 {MAX_COUNT} 之间")
            return

        self._count = count
        self._run_button.configure(state="disabled")
        self._results.clear()
        self._refresh()
        self._done = 0
        self._queue = list(self._blueprint)
        self._status.configure(text=f"准备测 {self._total} 个组件 × {count} 个…")
        self.after(60, self._step)

    def _step(self) -> None:
        if not self._queue:
            self._finish()
            return

        name, factory = self._queue.pop(0)
        self._status.configure(text=f"正在测 {name}…  {self._done}/{self._total}")

        try:
            self._results[name] = self._measure(name, factory, self._count)
        except Exception as exc:  # noqa: BLE001 - 测试脚本，失败要显示出来
            print(f"{name} 失败：{exc!r}")
            self._results[name] = (float("nan"), float("nan"))
        self._refresh()
        # 测完一个组件立刻处理一遍界面消息（拖动滚动条、窗口重绘等），
        # 否则每一步的长任务会连成一片，拖动会一卡一卡的。
        self.update()

        self._done += 1
        self._status.configure(text=f"已完成 {self._done}/{self._total}：{name}  × {self._count} 个")
        self.after(20, self._step)

    def _measure(self, name: str, factory: Factory, count: int) -> tuple[float, float]:
        """建 count 个 → 测创建；再 pack + update 测布局绘制；最后销毁。返回 (ms/个, ms/个)。"""
        # 先完整走一遍「建 → 摆 → 显示 → 销毁」，把首帧（字体加载、画布初始化）的开销吃掉，
        # 否则数量小时这一笔会摊到每个控件上，数据会大一个数量级。
        warm = factory(self._sandbox)
        warm.pack(fill="x", padx=4, pady=1)
        self._sandbox.update_idletasks()
        warm.destroy()

        started = time.perf_counter()
        widgets = [factory(self._sandbox) for _ in range(count)]
        created = time.perf_counter() - started

        started = time.perf_counter()
        for widget in widgets:
            widget.pack(fill="x", padx=4, pady=1)
        self._sandbox.update_idletasks()
        laid_out = time.perf_counter() - started

        # 分页等控件构造时会 after_idle 排一次重建，先让排队的回调跑完再销毁，
        # 否则销毁后回调访问已不存在的部件会抛 invalid command name。
        self._sandbox.update_idletasks()
        for widget in widgets:
            widget.destroy()

        create_ms = created * 1000 / count
        layout_ms = laid_out * 1000 / count
        print(
            f"{name:<16} n={count:<5} create={create_ms:8.4f} ms/个  "
            f"layout={layout_ms:8.4f} ms/个  total={create_ms + layout_ms:8.4f} ms/个"
        )
        return create_ms, layout_ms

    # ------------------------------------------------------------------ 收尾
    def _finish(self) -> None:
        self._run_button.configure(state="normal")
        ranked = sorted(self._names, key=lambda name: -self._total_ms(name))
        self._refresh(ordered=True)
        self._status.configure(
            text=f"全部测完；按合计从慢到快排序，最慢三个：{'、'.join(ranked[:3])}。"
        )


def main() -> None:
    app = BenchmarkApp()
    if "--auto" in sys.argv:
        app.after(600, app._run)
        app.after(120000, app.destroy)
    app.mainloop()


if __name__ == "__main__":
    main()
