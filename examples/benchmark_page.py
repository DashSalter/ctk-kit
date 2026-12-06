"""组件创建 / 布局绘制速度测试：逐个控件测「创建」与「布局+绘制」两段耗时。

弹层、对话框需要交互且建起来会阻塞，不纳入测试；跑完按合计从慢到快排序。
"""
from __future__ import annotations

import argparse
import cProfile
import hashlib
import json
import platform
import pstats
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ctk_kit as kit
from ctk_kit import tokens as T

DEFAULT_COUNT = 5
MAX_COUNT = 2000
DEFAULT_RECORD_DIR = ROOT / "benchmark_results"
Factory = Callable[[object], object]


def _run_stamp() -> str:
    """运行时间戳，用作结果文件名。"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _resolve_record_path(
    record: str | None, record_dir: str | None
) -> tuple[Path, Path | None]:
    """返回（结果目录，显式文件）；显式文件为 None 时按运行时间自动命名。"""
    if record:
        path = Path(record).expanduser()
        if path.suffix.lower() == ".json":
            return path.parent, path
        return path, None
    directory = Path(record_dir).expanduser() if record_dir else DEFAULT_RECORD_DIR
    return directory, None


def _script_meta() -> dict:
    """记录 benchmark_page.py 自身信息，便于对比不同版本的结果。"""
    script = Path(__file__).resolve()
    try:
        raw = script.read_bytes()
    except OSError:
        return {"path": str(script)}
    return {
        "path": str(script),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "modified": datetime.fromtimestamp(script.stat().st_mtime).isoformat(
            timespec="seconds"
        ),
        "size": len(raw),
    }


def _blueprints() -> list[tuple[str, Factory]]:
    """返回 (名称, 工厂) 列表，顺序即测试顺序。"""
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


class BenchmarkRecorder:
    """把基准结果写成 JSON，便于优化前后直接对比。"""

    def __init__(self, directory: Path, path: Path | None = None) -> None:
        self.directory = directory
        self.explicit_path = path
        self.path = path or directory / f"benchmark_{_run_stamp()}.json"
        self.data: dict = {
            "meta": {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "python": platform.python_version(),
                "platform": platform.platform(),
                "ctk_version": kit.ctk.__version__,
                "benchmark_script": _script_meta(),
            },
            "components": {},
        }

    def start_run(self) -> Path:
        """每次运行生成按启动时间命名的文件；显式路径则沿用。"""
        if self.explicit_path is None:
            self.path = self.directory / f"benchmark_{_run_stamp()}.json"
        else:
            self.path = self.explicit_path
        self.data["meta"]["run_started"] = datetime.now().isoformat(timespec="seconds")
        return self.path

    def set_meta(self, **kwargs) -> None:
        self.data["meta"].update(kwargs)

    def record_components(
        self, results: dict[str, tuple[float, float]], count: int
    ) -> None:
        rows = {
            name: {"create_ms": round(create, 4), "layout_ms": round(layout, 4)}
            for name, (create, layout) in results.items()
            if create == create and layout == layout  # 过滤 NaN
        }
        self.data["count"] = count
        self.data["components"] = rows
        self.data["components_total_ms"] = round(
            sum(row["create_ms"] + row["layout_ms"] for row in rows.values()), 4
        )

    def record_page(self, page: dict) -> None:
        self.data["page_build"] = page

    def record_theme(self, theme: dict) -> None:
        self.data["theme_switch"] = theme

    def record_idle(self, idle: dict) -> None:
        self.data["idle_cpu"] = idle

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
        )


class BenchmarkApp(kit.App):
    def __init__(
        self,
        *,
        record_path: str | Path | None = None,
        record_dir: str | Path | None = None,
        idle_seconds: float = 10.0,
        theme_cycles: int = 6,
        profile: bool = False,
    ) -> None:
        super().__init__(size=(1000, 820))
        self.title("组件创建 / 布局绘制速度测试")

        self._blueprint = _blueprints()
        self._names = [name for name, _factory in self._blueprint]
        self._queue: list[tuple[str, Factory]] = []
        self._results: dict[str, tuple[float, float]] = {}
        self._done = 0
        self._total = len(self._blueprint)
        self._count = DEFAULT_COUNT
        self._auto = False
        self._idle_seconds = max(1.0, float(idle_seconds))
        self._theme_cycles = max(1, int(theme_cycles))
        self._profile = bool(profile)
        directory, explicit = _resolve_record_path(
            str(record_path) if record_path else None,
            str(record_dir) if record_dir else None,
        )
        self._recorder = BenchmarkRecorder(directory, explicit)
        self._page_result: dict | None = None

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
        self._save_switch = kit.Switch(toolbar, text="保存结果", value=True)
        self._save_switch.pack(side="left", padx=(12, 0))
        self._status = kit.CTkLabel(
            toolbar,
            text="输入数量后点「开始测试」；每测完一个组件，表格里更新一行。",
            font=T.FONT_SMALL,
            text_color=T.COLOR_MUTED,
        )
        self._status.pack(side="left", padx=(12, 0))

        info = f"Python {platform.python_version()} · {self._total} 个组件 · 结果实时写入表格；「保存结果」打开时另存文件"
        kit.HintLabel(self, info).pack(fill="x", padx=24, pady=(0, 6))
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

        # 隐藏页：主题切换基准用，验证不可见控件能否跳过重绘
        self._hidden = kit.ctk.CTkToplevel(self)
        self._hidden.withdraw()
        hidden_frame = kit.CTkFrame(self._hidden)
        hidden_frame.pack(fill="both", expand=True)
        for index in range(60):
            kit.Label(hidden_frame, f"隐藏页 {index}").pack(fill="x", pady=1)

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
        self._recorder.start_run()
        self._run_button.configure(state="disabled")
        self._results.clear()
        self._refresh()
        self._done = 0
        if self._auto:
            self._status.configure(text="页面构建基准…")
            self.update()
            self._page_result = self._bench_page_profiled()
            self.update()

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
        # 每个组件测完先处理一轮界面消息，否则长任务连成一片会卡拖动。
        self.update()

        self._done += 1
        self._status.configure(text=f"已完成 {self._done}/{self._total}：{name}  × {self._count} 个")
        self.after(20, self._step)

    def _measure(self, name: str, factory: Factory, count: int) -> tuple[float, float]:
        """测 count 个控件的创建与布局耗时，返回 (创建 ms/个, 布局 ms/个)。"""
        # 先预热一轮，把首帧字体加载、画布初始化的开销挡在计时之外。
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

        # 先跑完排队的 after_idle 回调再销毁，否则会抛 invalid command name。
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

    # ------------------------------------------------------------------ 基准记录
    def _bench_page_profiled(self) -> dict:
        """页面构建基准；开启 --profile 时额外输出 cProfile 统计。"""
        if not self._profile:
            return self._bench_page()

        profiler = cProfile.Profile()
        profiler.enable()
        result = self._bench_page()
        profiler.disable()

        profile_path = self._recorder.path.with_suffix(".prof")
        profile_path.parent.mkdir(parents=True, exist_ok=True)
        profiler.dump_stats(str(profile_path))
        print(f"\ncProfile 已写入 {profile_path}")
        pstats.Stats(profiler).sort_stats("cumulative").print_stats(20)
        return result

    def _bench_page(self) -> dict:
        """把所有组件各建一个，记录创建 / 布局 / 合计的中位数。"""

        def build() -> None:
            host = kit.CTkFrame(self._sandbox, fg_color=T.COLOR_BG)
            host.pack(fill="both", expand=True)
            widgets = [factory(host) for _, factory in self._blueprint]
            self._sandbox.update_idletasks()
            for widget in widgets:
                widget.destroy()
            host.destroy()

        build()  # 预热
        samples: list[tuple[float, float]] = []
        for _ in range(3):
            started = time.perf_counter()
            host = kit.CTkFrame(self._sandbox, fg_color=T.COLOR_BG)
            host.pack(fill="both", expand=True)
            widgets = [factory(host) for _, factory in self._blueprint]
            created = time.perf_counter() - started

            started = time.perf_counter()
            for widget in widgets:
                widget.pack(fill="x", padx=2, pady=1)
            self._sandbox.update_idletasks()
            laid_out = time.perf_counter() - started

            samples.append((created * 1000, laid_out * 1000))
            self.update_idletasks()
            for widget in widgets:
                widget.destroy()
            host.destroy()

        creates = [item[0] for item in samples]
        layouts = [item[1] for item in samples]
        return {
            "samples": [
                {"create_ms": round(create, 2), "layout_ms": round(layout, 2)}
                for create, layout in samples
            ],
            "create_ms": round(statistics.median(creates), 2),
            "layout_ms": round(statistics.median(layouts), 2),
            "total_ms": round(
                statistics.median(create + layout for create, layout in samples), 2
            ),
        }

    def _bench_theme(self) -> dict:
        """切换 Light / Dark，记录每次切换的耗时（毫秒）。"""
        original = kit.ctk.get_appearance_mode()
        samples: list[float] = []
        for _ in range(self._theme_cycles):
            mode = "Light" if kit.ctk.get_appearance_mode() == "Dark" else "Dark"
            started = time.perf_counter()
            kit.ctk.set_appearance_mode(mode)
            self.update_idletasks()
            samples.append((time.perf_counter() - started) * 1000)

        kit.ctk.set_appearance_mode(original)
        self.update_idletasks()
        return {
            "cycles": self._theme_cycles,
            "samples_ms": [round(sample, 2) for sample in samples],
            "mean_ms": round(statistics.fmean(samples), 2),
            "median_ms": round(statistics.median(samples), 2),
            "min_ms": round(min(samples), 2),
            "max_ms": round(max(samples), 2),
        }

    def _bench_idle(self) -> dict:
        """跑指定秒数的事件循环，记录进程 CPU 时间与占比。"""
        seconds = self._idle_seconds
        started_cpu = time.process_time()
        started_wall = time.perf_counter()
        deadline = started_wall + seconds
        while time.perf_counter() < deadline:
            self.update()
            time.sleep(0.01)
        wall = time.perf_counter() - started_wall
        cpu = time.process_time() - started_cpu
        return {
            "seconds": round(wall, 2),
            "cpu_seconds": round(cpu, 2),
            "cpu_percent": round(cpu / wall * 100, 2) if wall else 0.0,
        }

    def _save_record(
        self,
        *,
        page: dict | None = None,
        theme: dict | None = None,
        idle: dict | None = None,
    ) -> Path | None:
        if not self._save_switch.get():
            print("\n存储开关已关闭，本次结果未写文件")
            return None
        self._recorder.set_meta(
            count=self._count,
            total_components=self._total,
            tk_scaling=float(self.tk.call("tk", "scaling")),
            screen=f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}",
        )
        if page is not None:
            self._recorder.record_page(page)
        if theme is not None:
            self._recorder.record_theme(theme)
        if idle is not None:
            self._recorder.record_idle(idle)
        self._recorder.save()
        print(f"\n基准已写入 {self._recorder.path}")
        return self._recorder.path

    # ------------------------------------------------------------------ 基线模式
    def _run_baseline(self) -> None:
        """只跑三项基线：页面构建、主题切换、空闲 CPU。"""
        self._recorder.start_run()
        self._run_button.configure(state="disabled")
        self._status.configure(text="页面构建基准…")
        self.update()
        page = self._bench_page_profiled()

        self._status.configure(text="主题切换基准…")
        self.update()
        theme = self._bench_theme()

        self._status.configure(text=f"空闲 CPU 基准（{self._idle_seconds:.0f} 秒）…")
        self.update()
        idle = self._bench_idle()

        saved = self._save_record(page=page, theme=theme, idle=idle)
        if saved:
            self._status.configure(text=f"基准已写入 {saved}")
        else:
            self._status.configure(text="存储已关闭，本次结果未写入文件")
        self._run_button.configure(state="normal")
        if self._auto:
            self.after(300, self.destroy)

    def _run_tail(self) -> None:
        """组件测完后补跑主题与空闲基准。"""
        self._status.configure(text="主题切换基准…")
        self.update()
        theme = self._bench_theme()

        self._status.configure(text=f"空闲 CPU 基准（{self._idle_seconds:.0f} 秒）…")
        self.update()
        idle = self._bench_idle()

        saved = self._save_record(page=self._page_result, theme=theme, idle=idle)
        if saved:
            self._status.configure(text=f"全部完成；结果已写入 {saved}")
        else:
            self._status.configure(text="全部完成；存储已关闭，本次未写入文件")
        self.after(300, self.destroy)

    # ------------------------------------------------------------------ 收尾
    def _finish(self) -> None:
        self._run_button.configure(state="normal")
        ranked = sorted(self._names, key=lambda name: -self._total_ms(name))
        self._refresh(ordered=True)
        self._recorder.record_components(self._results, self._count)
        if self._auto:
            self._status.configure(text="组件测试完成，开始主题/空闲基准…")
            self.after(200, self._run_tail)
        else:
            saved = self._save_record()
            tail = f"明细已写入 {saved}" if saved else "存储已关闭，本次未写文件"
            self._status.configure(
                text=f"全部测完；{tail}。最慢三个：{'、'.join(ranked[:3])}。"
            )


def _component_ms(row: dict) -> float:
    """单个组件的创建 + 布局合计（毫秒/个）。"""
    return float(row.get("create_ms", 0.0)) + float(row.get("layout_ms", 0.0))


def _format_delta(before: float, after: float, unit: str = "ms") -> str:
    diff = after - before
    percent = diff / before * 100 if before else 0.0
    trend = "变快" if diff < 0 else ("变慢" if diff > 0 else "持平")
    return (
        f"{before:.2f} → {after:.2f} {unit}  "
        f"{diff:+.2f} / {percent:+.1f}%（{trend}）"
    )


def _compare_records(before_path: Path, after_path: Path) -> None:
    """对比两份结果 JSON，按组件改善幅度从大到小打印。"""
    try:
        before = json.loads(before_path.read_text(encoding="utf-8"))
        after = json.loads(after_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"读取失败：{exc}")
        return

    print(f"基线：{before_path}")
    print(f"对比：{after_path}\n")

    old_script = before.get("meta", {}).get("benchmark_script", {})
    new_script = after.get("meta", {}).get("benchmark_script", {})
    if old_script.get("sha256") and new_script.get("sha256"):
        if old_script["sha256"] != new_script["sha256"]:
            print("注意：两份结果的 benchmark_page.py 版本不同，对比仅供参考。\n")

    count = min(int(before.get("count", 0)), int(after.get("count", 0)))
    if 0 < count < 3:
        print(f"提示：每组件仅测 {count} 次，噪声较大；建议 --count 5 或 10。\n")
    for label, section, key, unit in (
        ("页面构建", "page_build", "total_ms", "ms"),
        ("主题切换", "theme_switch", "median_ms", "ms"),
        ("空闲 CPU", "idle_cpu", "cpu_percent", "%"),
    ):
        old = before.get(section, {}).get(key)
        new = after.get(section, {}).get(key)
        if old is not None and new is not None:
            print(f"{label:<8}{_format_delta(float(old), float(new), unit)}")

    old_rows = before.get("components") or {}
    new_rows = after.get("components") or {}
    if not old_rows or not new_rows:
        print("\n至少一份结果没有组件明细；请用 --auto 运行后再对比。")
        return

    table = []
    for name in sorted(set(old_rows) | set(new_rows)):
        old_row = old_rows.get(name)
        new_row = new_rows.get(name)
        if not old_row or not new_row:
            table.append((name, None, None, None))
            continue
        old_total = _component_ms(old_row)
        new_total = _component_ms(new_row)
        if old_total != old_total or new_total != new_total:  # 过滤 NaN
            table.append((name, old_total, new_total, None))
            continue
        table.append((name, old_total, new_total, new_total - old_total))

    table.sort(key=lambda item: (item[3] is None, item[3] if item[3] is not None else 0.0))

    print("\n组件                         前 ms     后 ms    变化 ms    幅度")
    for name, old_total, new_total, diff in table:
        if diff is None:
            print(f"{name:<26} {'—':>8} {'—':>8} {'—':>9} {'—':>8}")
            continue
        percent = f"{diff / old_total * 100:+.1f}%" if old_total else "—"
        print(
            f"{name:<26} {old_total:>8.2f} {new_total:>8.2f} "
            f"{diff:>+9.2f} {percent:>8}"
        )
    print("\n变化为负表示更快；组件按改善幅度从大到小排序。")


def _latest_records(directory: Path) -> tuple[Path, Path] | None:
    """结果目录里按修改时间取最近两份 JSON。"""
    files = sorted(
        directory.glob("benchmark_*.json"),
        key=lambda path: path.stat().st_mtime,
    )
    if len(files) < 2:
        return None
    return files[-2], files[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description="组件创建/布局、主题切换与空闲 CPU 基准")
    parser.add_argument(
        "--auto", action="store_true", help="自动跑全部组件并记录每组件明细"
    )
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="只跑页面构建/主题切换/空闲 CPU 三项汇总，不含每组件明细",
    )
    parser.add_argument(
        "--record",
        default=None,
        help="精确结果文件路径；给目录时按运行时间自动命名",
    )
    parser.add_argument(
        "--record-dir",
        default=None,
        help=f"结果目录，默认 {DEFAULT_RECORD_DIR}",
    )
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT, help="每个组件的数量")
    parser.add_argument("--idle", type=float, default=10.0, help="空闲 CPU 采样秒数")
    parser.add_argument("--theme-cycles", type=int, default=6, help="主题切换次数")
    parser.add_argument("--profile", action="store_true", help="输出 cProfile 统计")
    parser.add_argument("--no-save", action="store_true", help="关闭文件存储，仅显示表格")
    parser.add_argument(
        "--compare",
        nargs=2,
        metavar=("BEFORE", "AFTER"),
        help="对比两份结果 JSON，不启动界面",
    )
    parser.add_argument(
        "--compare-latest",
        action="store_true",
        help="对比结果目录里最近两份 JSON",
    )
    args = parser.parse_args()

    if args.compare:
        _compare_records(Path(args.compare[0]), Path(args.compare[1]))
        return
    if args.compare_latest:
        directory = Path(args.record_dir) if args.record_dir else DEFAULT_RECORD_DIR
        pair = _latest_records(directory)
        if pair is None:
            print(f"{directory} 里不足两份结果")
            return
        _compare_records(*pair)
        return

    if not 1 <= args.count <= MAX_COUNT:
        parser.error(f"--count 要在 1 到 {MAX_COUNT} 之间")

    app = BenchmarkApp(
        record_path=args.record,
        record_dir=args.record_dir,
        idle_seconds=args.idle,
        theme_cycles=args.theme_cycles,
        profile=args.profile,
    )
    app._auto = bool(args.auto or args.baseline)
    if args.no_save:
        app._save_switch.set(False)
    if args.baseline:
        app.after(600, app._run_baseline)
    elif args.auto:
        app._count_entry.set(str(args.count))
        app.after(600, app._run)
    app.mainloop()


if __name__ == "__main__":
    main()
