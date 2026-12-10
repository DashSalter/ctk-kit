"""轻量行为树示例：开始节点固定，其余节点可增删、拖动、连线并模拟执行。

运行：
    python examples/behavior_tree/main.py
"""

from __future__ import annotations

import json
import sys
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from conf_base import ConfigBase, Section

import ctk_kit as kit
from ctk_kit import tokens as T

from editor import TreeCanvas
from tree_model import (
    CATEGORIES,
    CATEGORY_COLORS,
    SAMPLE_PATH,
    SPECS,
    TreeModel,
    execute,
)


class SessionState(ConfigBase):
    """用 conf_base 记住上次编辑的树和面板状态。"""

    _path = str(Path.home() / ".ctk-kit" / "behavior_tree.json")

    session = Section("session")
    tree_json = session.field(default="")
    palette_open = session.field(default=True)
    log_open = session.field(default=False)


class BehaviorTreeApp:
    """窗口 + 左侧节点库 + 中间画布 + 右侧属性 + 底部日志。"""

    def __init__(self) -> None:
        self.app = kit.App(
            title="行为树 · 轻量版",
            size=(1180, 780),
            min_size=(980, 660),
            center=True,
        )
        self.app.protocol("WM_DELETE_WINDOW", self._close)

        saved_palette = self._saved_flag("palette_open", True)
        saved_log = self._saved_flag("log_open", False)

        self.model = self._restore_model()
        self._running = False
        self._after_id: str | None = None
        self._plan: list = []
        self._palette_open = True
        self._log_open = False

        self._build_top()
        self._build_log()
        self._build_body()

        if not saved_palette:
            self._toggle_palette()
        if saved_log:
            self._toggle_log()

        self.canvas.select(None)
        if len(self.model.nodes) > 1:
            self._log(f"已恢复上次的行为树（{len(self.model.nodes)} 个节点）。")
        else:
            self._log("默认只有「开始」节点。左侧添加节点，拖动节点布局，按住节点下方圆点拖到目标节点即可连线。")
        self.app.focus_force()

    # —— 状态持久化（conf_base）——
    def _restore_model(self) -> TreeModel:
        """读取上次保存的树；没有记录或数据损坏时从默认树开始。"""
        try:
            raw = str(SessionState.tree_json.value or "").strip()
            if raw:
                return TreeModel.from_dict(json.loads(raw))
        except Exception:  # noqa: BLE001 - 配置损坏不该阻止程序启动
            pass
        return TreeModel()

    @staticmethod
    def _saved_flag(name: str, default: bool) -> bool:
        try:
            return bool(getattr(SessionState, name).value)
        except Exception:  # noqa: BLE001
            return default

    def _persist(self) -> None:
        """把当前树和面板状态写回 conf_base。"""
        try:
            SessionState.tree_json.value = json.dumps(
                self.model.to_dict(), ensure_ascii=False
            )
            SessionState.palette_open.value = self._palette_open
            SessionState.log_open.value = self._log_open
        except Exception:  # noqa: BLE001 - 持久化失败不影响继续编辑
            pass

    # —— 布局 ——
    def _build_top(self) -> None:
        top = kit.Frame(self.app, fg_color=T.COLOR_SIDE, height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        kit.Label(top, "行为树 · 轻量版").pack(side="left", padx=(16, 10))
        kit.HintLabel(top, "开始节点默认存在、不可删除").pack(side="left")

        kit.PrimaryButton(top, "运行", self._run, width=88, height=34).pack(
            side="right", padx=(0, 16), pady=12
        )
        kit.SecondaryButton(top, "停止", self._stop, width=76, height=34).pack(
            side="right", padx=(0, 8), pady=12
        )
        kit.DangerButton(top, "删除选中", self._delete_selected, width=100, height=34).pack(
            side="right", padx=(0, 8), pady=12
        )
        kit.SecondaryButton(top, "保存", self._save, width=76, height=34).pack(
            side="right", padx=(0, 8), pady=12
        )
        kit.SecondaryButton(top, "读取示例", self._load, width=96, height=34).pack(
            side="right", padx=(0, 8), pady=12
        )
        kit.SecondaryButton(top, "复位视图", self._reset_view, width=92, height=34).pack(
            side="right", padx=(0, 8), pady=12
        )

    def _build_body(self) -> None:
        body = kit.Frame(self.app, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=212)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, minsize=268)
        self._body = body

        self.palette = kit.Frame(
            body,
            fg_color=T.COLOR_CARD,
            corner_radius=T.RADIUS_SMALL,
            border_width=1,
            border_color=T.COLOR_BORDER,
        )
        self.palette.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        palette_head = kit.Frame(self.palette, fg_color="transparent")
        palette_head.pack(fill="x", padx=10, pady=(8, 2))
        self.palette_title = kit.Label(palette_head, "节点库")
        self.palette_title.pack(side="left")
        self.palette_toggle = kit.IconButton(
            palette_head, "chevron-left", self._toggle_palette, size=26, icon_size=15
        )
        self.palette_toggle.pack(side="right")

        self.palette_body = kit.Scrollable(self.palette)
        # 左右留出边框位置：子控件是矩形窗口，贴边会把圆角边框盖掉。
        self.palette_body.pack(fill="both", expand=True, padx=(1, 2), pady=(0, 1))

        self._group_bodies: dict[str, tk.Misc] = {}
        self._group_toggles: dict[str, kit.IconButton] = {}
        self._group_open: dict[str, bool] = {}

        for category, label, types in CATEGORIES:
            group = kit.Frame(self.palette_body, fg_color="transparent")
            group.pack(fill="x", pady=(8, 0))

            head = kit.Frame(group, fg_color="transparent")
            head.pack(fill="x", padx=10)
            dot = kit.Frame(
                head,
                fg_color=CATEGORY_COLORS[category],
                width=8,
                height=8,
                corner_radius=4,
            )
            dot.pack(side="left", padx=(2, 6))
            title = kit.Label(head, label)
            title.pack(side="left")
            toggle = kit.IconButton(
                head,
                "chevron-down",
                lambda key=category: self._toggle_group(key),
                size=22,
                icon_size=13,
            )
            toggle.pack(side="right")

            # 点分类标题 / 圆点也能展开收起，不只有箭头可点。
            for widget in (head, dot, title):
                widget.bind(
                    "<Button-1>",
                    lambda _event, key=category: self._toggle_group(key),
                )
            title.configure(cursor="hand2")
            dot.configure(cursor="hand2")

            group_body = kit.Frame(group, fg_color="transparent")
            group_body.pack(fill="x")
            for node_type in types:
                spec = SPECS[node_type]
                kit.SecondaryButton(
                    group_body,
                    spec.label,
                    command=lambda t=node_type: self._add_node(t),
                    height=32,
                ).pack(fill="x", padx=16, pady=(6, 0))
                kit.HintLabel(group_body, spec.summary).pack(fill="x", padx=16)

            self._group_bodies[category] = group_body
            self._group_toggles[category] = toggle
            self._group_open[category] = True

        self.palette_footer = kit.HintLabel(
            self.palette,
            "滚轮缩放 · 拖动空白平移\n双击空白复位视图",
        )
        self.palette_footer.pack(side="bottom", fill="x", padx=16, pady=(0, 10))

        self.canvas = TreeCanvas(
            body,
            self.model,
            on_select=self._refresh_props,
            on_change=self._on_tree_changed,
            on_message=self._log,
            on_notice=self._notice,
        )
        self.canvas.grid(row=0, column=1, sticky="nsew")

        self.props_panel = kit.Frame(
            body,
            fg_color=T.COLOR_CARD,
            corner_radius=T.RADIUS_SMALL,
            border_width=1,
            border_color=T.COLOR_BORDER,
        )
        self.props_panel.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        props_head = kit.Frame(self.props_panel, fg_color="transparent")
        props_head.pack(fill="x", padx=14, pady=(10, 4))
        kit.Label(props_head, "属性").pack(side="left")
        self.props_body = kit.Frame(self.props_panel, fg_color="transparent")
        # 和节点库 / 日志一样：透明子 Frame 是矩形窗口，贴边会盖掉父面板的边框和圆角。
        self.props_body.pack(
            fill="both", expand=True, padx=(1, 2), pady=(0, T.RADIUS_SMALL + 1)
        )

    def _toggle_palette(self) -> None:
        """节点库向左收起 / 展开。"""
        self._palette_open = not self._palette_open
        if self._palette_open:
            self.palette_title.pack(side="left", before=self.palette_toggle)
            self.palette_body.pack(fill="both", expand=True, padx=(1, 2), pady=(0, 1))
            self.palette_footer.pack(side="bottom", fill="x", padx=16, pady=(0, 10))
            self.palette_toggle.set_icon("chevron-left")
            self._body.grid_columnconfigure(0, minsize=212)
        else:
            self.palette_title.pack_forget()
            self.palette_body.pack_forget()
            self.palette_footer.pack_forget()
            self.palette_toggle.set_icon("chevron-right")
            self._body.grid_columnconfigure(0, minsize=52)
        self._persist()

    def _toggle_group(self, category: str) -> None:
        """展开 / 收起节点库里的一个分类。"""
        opened = not self._group_open[category]
        self._group_open[category] = opened
        body = self._group_bodies[category]
        toggle = self._group_toggles[category]
        if opened:
            body.pack(fill="x")
            toggle.set_icon("chevron-down")
        else:
            body.pack_forget()
            toggle.set_icon("chevron-right")

    def _build_log(self) -> None:
        self.log_panel = kit.Frame(
            self.app,
            fg_color=T.COLOR_CARD,
            corner_radius=T.RADIUS_SMALL,
            border_width=1,
            border_color=T.COLOR_BORDER,
        )
        self.log_panel.pack(side="bottom", fill="x", padx=14, pady=(10, 14))

        log_head = kit.Frame(self.log_panel, fg_color="transparent")
        log_head.pack(fill="x", padx=12, pady=(8, 6))
        log_title = kit.Label(log_head, "执行日志")
        log_title.pack(side="left")
        self.log_toggle = kit.IconButton(
            log_head, "chevron-down", self._toggle_log, size=26, icon_size=15
        )
        self.log_toggle.pack(side="right")
        log_head.bind("<Button-1>", lambda _event: self._toggle_log())
        log_title.bind("<Button-1>", lambda _event: self._toggle_log())

        self.log_body = kit.Frame(self.log_panel, fg_color="transparent")
        self.log_area = kit.TextArea(
            self.log_body,
            height=112,
            readonly=True,
            show_counter=False,
            bg_color=T.COLOR_INPUT,
        )
        self.log_area.pack(fill="x", padx=12, pady=(0, 2))

    def _toggle_log(self) -> None:
        """日志默认收起，点标题或图标展开。"""
        self._log_open = not self._log_open
        if self._log_open:
            self.log_body.pack(fill="x", padx=(1, 2), pady=(0, T.RADIUS_SMALL + 1))
            self.log_toggle.set_icon("chevron-up")
        else:
            self.log_body.pack_forget()
            self.log_toggle.set_icon("chevron-down")
        self._persist()

    # —— 节点操作 ——
    def _add_node(self, node_type: str) -> None:
        node = self.canvas.add_node(node_type)
        self._log(f"已添加「{node.spec.label}」节点")

    def _delete_selected(self) -> None:
        self.canvas.delete_selected()

    def _notice(self, text: str) -> None:
        """一般操作提醒用顶部提示条，不写进执行日志。"""
        kit.notify(self.app, text, level="warn")

    def _reset_view(self) -> None:
        self.canvas.reset_view()
        self._log("视图已复位（100%）")

    def _on_tree_changed(self) -> None:
        """树结构或节点位置变了：刷新属性区并写回 conf_base。"""
        self._refresh_props_from_selection()
        self._persist()

    def _refresh_props_from_selection(self) -> None:
        self._refresh_props(self.canvas.selected)

    def _refresh_props(self, node_id: str | None) -> None:
        for child in self.props_body.winfo_children():
            child.destroy()

        node = self.model.nodes.get(node_id) if node_id else None
        if node is None:
            kit.HintLabel(
                self.props_body,
                "选中节点后，在这里编辑参数。",
            ).pack(fill="x", padx=16, pady=(16, 4))
            kit.HintLabel(
                self.props_body,
                "「开始」是默认入口：不能删除，也不能作为子节点。",
            ).pack(fill="x", padx=16)
            return

        kit.Label(self.props_body, node.spec.label).pack(
            anchor="w", padx=16, pady=(14, 0)
        )
        kit.HintLabel(self.props_body, node.spec.summary).pack(
            fill="x", padx=16, pady=(2, 2)
        )

        for item in node.spec.fields:
            kit.FieldLabel(self.props_body, item.label).pack(
                anchor="w", padx=16, pady=(10, 2)
            )
            if item.kind == "choice":
                choice = kit.DropField(
                    self.props_body,
                    values=list(item.choices),
                    select_only=True,
                    placeholder=item.label,
                    command=lambda value, key=item.key: self._set_field(
                        node, key, value
                    ),
                )
                choice.set(str(node.config.get(item.key, item.default)))
                choice.pack(fill="x", padx=16)
            else:
                entry = kit.CTkEntry(self.props_body)
                entry.insert(0, str(node.config.get(item.key, "")))
                entry.pack(fill="x", padx=16)
                entry.bind(
                    "<KeyRelease>",
                    lambda _event, key=item.key, box=entry: self._set_field(
                        node, key, box.get()
                    ),
                )

        if node.spec.fields:
            kit.HintLabel(
                self.props_body, "修改后画布上的节点会立刻更新。"
            ).pack(fill="x", padx=16, pady=(10, 0))

        delete = kit.DangerButton(self.props_body, "删除这个节点", self._delete_selected)
        delete.pack(fill="x", padx=16, pady=(14, 4))
        if not node.spec.removable:
            delete.configure(state="disabled")
            kit.HintLabel(
                self.props_body, "开始节点默认存在，不能删除。"
            ).pack(fill="x", padx=16)

    def _set_field(self, node, key: str, raw: str) -> None:
        item = next((field for field in node.spec.fields if field.key == key), None)
        if item is None:
            return
        if item.kind == "int":
            try:
                value = int(str(raw).strip() or 0)
            except ValueError:
                value = 0
        else:
            value = str(raw)
        node.config[key] = value
        self.canvas.redraw()
        self._persist()

    # —— 运行 ——
    def _run(self) -> None:
        self._stop(silent=True)
        self._plan = self.model.execution_order()
        if not self._plan:
            self._log("没有可执行的节点")
            return
        self._running = True
        self._log("开始执行（会真实启动程序、移动鼠标、按键）")
        self._step()

    def _step(self) -> None:
        if not self._running:
            return
        if not self._plan:
            self._running = False
            self.canvas.set_active(None)
            self._log("执行结束")
            return
        node = self._plan.pop(0)
        self.canvas.set_active(node.node_id)
        ok, message = execute(node)
        self._log(message)
        if not ok:
            self._running = False
            self.canvas.set_active(None)
            self._log("执行中断：节点失败")
            return
        wait = 260
        if node.node_type == "delay":
            try:
                wait = max(10, int(node.config.get("ms", 260)))
            except (TypeError, ValueError):
                wait = 260
        self._after_id = self.app.after(wait, self._step)

    def _stop(self, silent: bool = False) -> None:
        if self._after_id is not None:
            self.app.after_cancel(self._after_id)
            self._after_id = None
        if self._running:
            self._running = False
            self.canvas.set_active(None)
            if not silent:
                self._log("已停止执行")

    # —— 保存 / 读取 ——
    def _save(self) -> None:
        path = self.model.save()
        self._log(f"已保存到 {path.name}")

    def _load(self) -> None:
        if not SAMPLE_PATH.exists():
            self._log("示例文件 sample_tree.json 不存在")
            return
        self._stop(silent=True)
        self.model = TreeModel.load(SAMPLE_PATH)
        self.canvas.set_model(self.model)
        self._persist()
        self._log("已读取示例树：开始 → 运行程序 → 点击 → 延时 → 按键")

    # —— 日志 ——
    def _log(self, text: str) -> None:
        self.log_area.append(f"{time.strftime('%H:%M:%S')}  {text}\n")
        try:
            self.log_area.textbox.see("end")
        except tk.TclError:  # 窗口销毁过程中不再滚动
            pass

    def _close(self) -> None:
        self._persist()
        self._stop(silent=True)
        self.app.destroy()

    def run(self) -> None:
        self.app.mainloop()


if __name__ == "__main__":
    BehaviorTreeApp().run()
