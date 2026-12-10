"""轻量行为树：节点定义、数据模型、保存读取与模拟执行。

只依赖标准库；执行阶段只记录日志，不真正操控鼠标键盘。
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib import request as urlrequest

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_PATH = BASE_DIR / "sample_tree.json"


@dataclass(frozen=True)
class FieldSpec:
    """节点参数：文本 / 整数 / 选项。"""

    key: str
    label: str
    kind: str = "text"
    default: Any = ""
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class NodeSpec:
    """一种节点：类型、名称、分类与参数表。"""

    type: str
    label: str
    category: str  # start / action
    summary: str
    fields: tuple[FieldSpec, ...] = ()
    removable: bool = True


SPECS: dict[str, NodeSpec] = {
    "start": NodeSpec(
        "start", "开始", "basic", "行为树入口，默认存在，不可删除", removable=False
    ),
    "delay": NodeSpec(
        "delay",
        "延时",
        "basic",
        "真实等待一段时间",
        (FieldSpec("ms", "毫秒", "int", 600),),
    ),
    "click": NodeSpec(
        "click",
        "点击",
        "mouse",
        "真实鼠标点击（屏幕坐标）",
        (
            FieldSpec("x", "X 坐标", "int", 720),
            FieldSpec("y", "Y 坐标", "int", 480),
            FieldSpec("button", "鼠标键", "choice", "左键", ("左键", "右键", "中键")),
        ),
    ),
    "double_click": NodeSpec(
        "double_click",
        "双击",
        "mouse",
        "真实鼠标双击（屏幕坐标）",
        (
            FieldSpec("x", "X 坐标", "int", 720),
            FieldSpec("y", "Y 坐标", "int", 480),
        ),
    ),
    "move": NodeSpec(
        "move",
        "移动鼠标",
        "mouse",
        "把鼠标移到屏幕坐标",
        (
            FieldSpec("x", "X 坐标", "int", 600),
            FieldSpec("y", "Y 坐标", "int", 400),
        ),
    ),
    "scroll": NodeSpec(
        "scroll",
        "滚轮",
        "mouse",
        "真实滚动鼠标滚轮",
        (
            FieldSpec(
                "direction", "方向", "choice", "向上", ("向上", "向下", "向左", "向右")
            ),
            FieldSpec("clicks", "格数", "int", 3),
        ),
    ),
    "key": NodeSpec(
        "key",
        "按键",
        "keyboard",
        "真实按下键盘按键",
        (FieldSpec("key", "按键", "text", "enter"),),
    ),
    "text": NodeSpec(
        "text",
        "输入文本",
        "keyboard",
        "逐字键入英文 / 数字 / 符号",
        (FieldSpec("text", "文本", "text", "hello"),),
    ),
    "run": NodeSpec(
        "run",
        "运行程序",
        "program",
        "真实启动一个外部程序",
        (
            FieldSpec("path", "程序路径", "text", "notepad.exe"),
            FieldSpec("args", "启动参数", "text", ""),
        ),
    ),
    "open_url": NodeSpec(
        "open_url",
        "打开网址",
        "program",
        "用默认浏览器打开链接",
        (FieldSpec("url", "网址", "text", "https://www.example.com"),),
    ),
    "http": NodeSpec(
        "http",
        "HTTP 请求",
        "network",
        "发请求，日志里回显状态码",
        (
            FieldSpec("url", "网址", "text", "https://www.example.com"),
            FieldSpec("method", "方法", "choice", "GET", ("GET", "POST")),
            FieldSpec("body", "请求体", "text", ""),
        ),
    ),
    "beep": NodeSpec(
        "beep",
        "蜂鸣",
        "system",
        "响一声，可当报警提示",
        (
            FieldSpec("frequency", "频率 Hz", "int", 880),
            FieldSpec("ms", "时长 ms", "int", 400),
        ),
    ),
}

#: 节点分类：(分类键, 中文名, 该分类下的节点)。
#: 分类颜色同时用于节点库圆点和画布上节点的色条。
CATEGORIES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("basic", "基础", ("delay",)),
    ("mouse", "鼠标", ("click", "double_click", "move", "scroll")),
    ("keyboard", "键盘", ("key", "text")),
    ("program", "程序", ("run", "open_url")),
    ("network", "网络", ("http",)),
    ("system", "系统", ("beep",)),
)

CATEGORY_COLORS: dict[str, str] = {
    "basic": "#3ddc97",
    "mouse": "#7c8cff",
    "keyboard": "#fbbf24",
    "program": "#c084fc",
    "network": "#38bdf8",
    "system": "#ff6b6b",
}

#: 左侧节点库的节点顺序（开始节点不在库里）。
PALETTE = tuple(node for _, _, types in CATEGORIES for node in types)


@dataclass
class Node:
    """画布上的一个节点。"""

    node_id: str
    node_type: str
    x: float
    y: float
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def spec(self) -> NodeSpec:
        return SPECS[self.node_type]

    def summary(self) -> str:
        """节点副标题：把关键参数拼成一句话。"""
        if self.node_type == "run":
            text = f"{self.config.get('path', '')} {self.config.get('args', '')}".strip()
            return text or "未设置程序"
        if self.node_type == "click":
            return (
                f"({self.config.get('x', 0)}, {self.config.get('y', 0)})"
                f" · {self.config.get('button', '左键')}"
            )
        if self.node_type in ("double_click", "move"):
            return f"({self.config.get('x', 0)}, {self.config.get('y', 0)})"
        if self.node_type == "scroll":
            return f"{self.config.get('direction', '向上')} · {self.config.get('clicks', 0)} 格"
        if self.node_type == "delay":
            return f"{self.config.get('ms', 0)} ms"
        if self.node_type == "key":
            return str(self.config.get("key") or "未设置按键")
        if self.node_type == "text":
            return str(self.config.get("text") or "未填写文本")
        if self.node_type in ("open_url", "http"):
            return str(self.config.get("url") or "未填写网址")
        if self.node_type == "beep":
            return f"{self.config.get('frequency', 0)} Hz · {self.config.get('ms', 0)} ms"
        if self.node_type == "start":
            return "行为树入口"
        return self.spec.summary


class TreeModel:
    """节点 + 父子连线；每个节点最多一个父节点，父节点可以有多个子节点。"""

    def __init__(self) -> None:
        self.nodes: dict[str, Node] = {}
        self.links: list[tuple[str, str]] = []  # (父 id, 子 id)
        self._next_id = 1
        self.add("start", 440, 100)

    # —— 增删 ——
    def add(self, node_type: str, x: float, y: float) -> Node:
        node_id = f"n{self._next_id}"
        self._next_id += 1
        spec = SPECS[node_type]
        config = {item.key: item.default for item in spec.fields}
        node = Node(node_id, node_type, x, y, config)
        self.nodes[node_id] = node
        return node

    def remove(self, node_id: str) -> bool:
        """删除节点；它的子节点会挂到原来的父节点下，链路不断。"""
        node = self.nodes.get(node_id)
        if node is None or not node.spec.removable:
            return False
        parent_id = self.parent_of(node_id)
        child_ids = self.children(node_id)
        self.nodes.pop(node_id)
        self.links = [link for link in self.links if node_id not in link]
        if parent_id is not None:
            for child_id in child_ids:
                self.links.append((parent_id, child_id))
        return True

    # —— 查询 ——
    def start_node(self) -> Node | None:
        for node in self.nodes.values():
            if node.node_type == "start":
                return node
        return None

    def children(self, node_id: str) -> list[str]:
        return [child for parent, child in self.links if parent == node_id]

    def parent_of(self, node_id: str) -> str | None:
        for parent, child in self.links:
            if child == node_id:
                return parent
        return None

    def is_ancestor(self, ancestor_id: str, node_id: str) -> bool:
        """``ancestor_id`` 是否是 ``node_id`` 的祖先。"""
        current = self.parent_of(node_id)
        while current is not None:
            if current == ancestor_id:
                return True
            current = self.parent_of(current)
        return False

    # —— 连线 ——
    def connect(self, parent_id: str, child_id: str) -> tuple[bool, str]:
        """把 ``child_id`` 挂到 ``parent_id`` 下，失败时返回原因。"""
        parent = self.nodes.get(parent_id)
        child = self.nodes.get(child_id)
        if parent is None or child is None:
            return False, "节点不存在"
        if parent_id == child_id:
            return False, "不能连到自己"
        if child.node_type == "start":
            return False, "开始节点不能作为子节点"
        if self.is_ancestor(child_id, parent_id):
            return False, "会形成环，换个父节点"
        if self.parent_of(child_id) is not None:
            return False, "该节点已经有父节点了"
        self.links.append((parent_id, child_id))
        return True, ""

    def disconnect(self, child_id: str) -> None:
        self.links = [link for link in self.links if link[1] != child_id]

    # —— 保存 / 读取 ——
    def to_dict(self) -> dict[str, Any]:
        return {
            "version": 1,
            "nodes": [
                {
                    "id": node.node_id,
                    "type": node.node_type,
                    "x": node.x,
                    "y": node.y,
                    "config": node.config,
                }
                for node in self.nodes.values()
            ],
            "links": [list(link) for link in self.links],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TreeModel":
        model = cls.__new__(cls)
        model.nodes = {}
        model.links = []
        model._next_id = 1
        for raw in data.get("nodes", []):
            node_type = raw.get("type", "")
            if node_type not in SPECS:
                continue
            defaults = {item.key: item.default for item in SPECS[node_type].fields}
            defaults.update(raw.get("config") or {})
            node = Node(
                str(raw.get("id", f"n{model._next_id}")),
                node_type,
                float(raw.get("x", 100)),
                float(raw.get("y", 100)),
                defaults,
            )
            model.nodes[node.node_id] = node
            model._next_id += 1
        for parent, child in data.get("links", []):
            if parent in model.nodes and child in model.nodes:
                if model.parent_of(child) is None and child != parent:
                    model.links.append((parent, child))
        if model.start_node() is None:
            model.nodes = {}
            model.links = []
            model.add("start", 440, 100)
        return model

    def save(self, path: Path = SAMPLE_PATH) -> Path:
        path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    @classmethod
    def load(cls, path: Path = SAMPLE_PATH) -> "TreeModel":
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))

    # —— 执行顺序 ——
    def execution_order(self) -> list[Node]:
        """从开始节点深度优先展开，返回执行顺序。"""
        start = self.start_node()
        if start is None:
            return []
        order: list[Node] = []
        stack = [start.node_id]
        while stack:
            node_id = stack.pop()
            node = self.nodes.get(node_id)
            if node is None:
                continue
            order.append(node)
            stack.extend(reversed(self.children(node_id)))
        return order


def describe(node: Node) -> str:
    """执行日志里的一行说明。"""
    if node.node_type == "start":
        return "开始"
    if node.node_type == "run":
        args = str(node.config.get("args", "")).strip()
        return f"运行程序：{node.config.get('path', '')} {args}".strip()
    if node.node_type == "click":
        return (
            f"点击 ({node.config.get('x')}, {node.config.get('y')})"
            f" · {node.config.get('button', '左键')}"
        )
    if node.node_type == "delay":
        return f"延时 {node.config.get('ms')} ms"
    if node.node_type == "key":
        return f"按键 {node.config.get('key')}"
    return node.spec.label


#: 鼠标键 → (按下, 抬起) 的 mouse_event 标志。
_MOUSE_FLAGS = {
    "左键": (0x0002, 0x0004),
    "右键": (0x0008, 0x0010),
    "中键": (0x0020, 0x0040),
}

#: 常用键名 → Windows 虚拟键码。
_KEY_CODES = {
    "enter": 0x0D,
    "space": 0x20,
    "tab": 0x09,
    "esc": 0x1B,
    "escape": 0x1B,
    "backspace": 0x08,
    "delete": 0x2E,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "ctrl": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73,
    "f5": 0x74, "f6": 0x75, "f7": 0x76, "f8": 0x77,
    "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
}


def _user32():
    """Windows 的 user32，非 Windows 返回 None。"""
    if sys.platform != "win32":
        return None
    import ctypes

    return ctypes.windll.user32


def _press_key(text: str) -> None:
    """按一次键：支持常用键名和单个字符。"""
    user32 = _user32()
    if user32 is None:
        raise RuntimeError("按键只支持 Windows")
    name = str(text).strip().lower()
    code = _KEY_CODES.get(name)
    if code is None:
        if len(name) != 1:
            raise ValueError(f"不认识的按键：{text!r}")
        code = user32.VkKeyScanW(ord(name)) & 0xFF
    user32.keybd_event(code, 0, 0, 0)
    user32.keybd_event(code, 0, 0x0002, 0)


def _click_at(x: int, y: int, button: str) -> None:
    """把鼠标移到坐标并点一次。"""
    user32 = _user32()
    if user32 is None:
        raise RuntimeError("鼠标操作只支持 Windows")
    down, up = _MOUSE_FLAGS.get(button, _MOUSE_FLAGS["左键"])
    user32.SetCursorPos(x, y)
    user32.mouse_event(down, 0, 0, 0, 0)
    user32.mouse_event(up, 0, 0, 0, 0)


def _type_text(text: str) -> None:
    """逐字键入；仅支持键盘上能直接打出的英文、数字与符号。"""
    user32 = _user32()
    if user32 is None:
        raise RuntimeError("键盘操作只支持 Windows")
    for char in text:
        scan = user32.VkKeyScanW(ord(char))
        if scan == -1:
            raise ValueError(f"无法键入字符 {char!r}，仅支持英文 / 数字 / 符号")
        code = scan & 0xFF
        shift = bool(scan & 0x0100)
        if shift:
            user32.keybd_event(0x10, 0, 0, 0)
        user32.keybd_event(code, 0, 0, 0)
        user32.keybd_event(code, 0, 0x0002, 0)
        if shift:
            user32.keybd_event(0x10, 0, 0x0002, 0)
        time.sleep(0.01)


def execute(node: Node) -> tuple[bool, str]:
    """真正执行一个节点；返回 (是否成功, 日志)。

    延时节点只写日志，真正等待由调用方的定时器完成。
    """
    try:
        if node.node_type == "start":
            return True, "开始"
        if node.node_type == "run":
            path = str(node.config.get("path", "")).strip()
            if not path:
                return False, "运行程序：程序路径为空"
            args = str(node.config.get("args", "")).strip()
            command = f'"{path}" {args}'.strip() if " " in path else f"{path} {args}".strip()
            subprocess.Popen(command, shell=True)
            return True, f"已启动程序：{command}"
        if node.node_type == "click":
            x = int(node.config.get("x", 0))
            y = int(node.config.get("y", 0))
            button = str(node.config.get("button", "左键"))
            _click_at(x, y, button)
            return True, f"已点击 ({x}, {y}) · {button}"
        if node.node_type == "double_click":
            x = int(node.config.get("x", 0))
            y = int(node.config.get("y", 0))
            _click_at(x, y, "左键")
            time.sleep(0.06)
            _click_at(x, y, "左键")
            return True, f"已双击 ({x}, {y})"
        if node.node_type == "move":
            user32 = _user32()
            if user32 is None:
                return False, "鼠标操作只支持 Windows"
            x = int(node.config.get("x", 0))
            y = int(node.config.get("y", 0))
            user32.SetCursorPos(x, y)
            return True, f"鼠标已移到 ({x}, {y})"
        if node.node_type == "scroll":
            user32 = _user32()
            if user32 is None:
                return False, "鼠标操作只支持 Windows"
            direction = str(node.config.get("direction", "向上"))
            clicks = abs(int(node.config.get("clicks", 1)))
            horizontal = direction in ("向左", "向右")
            step = 120 * clicks
            if direction in ("向下", "向左"):
                step = -step
            user32.mouse_event(0x1000 if horizontal else 0x0800, 0, 0, step, 0)
            return True, f"已滚动 {direction} {clicks} 格"
        if node.node_type == "delay":
            return True, f"延时 {node.config.get('ms')} ms"
        if node.node_type == "key":
            key = str(node.config.get("key", "")).strip()
            if not key:
                return False, "按键：没有填写按键名"
            _press_key(key)
            return True, f"已按键 {key}"
        if node.node_type == "text":
            text = str(node.config.get("text", ""))
            if not text:
                return False, "输入文本：文本框为空"
            _type_text(text)
            return True, f"已键入文本：{text}"
        if node.node_type == "open_url":
            url = str(node.config.get("url", "")).strip()
            if not url:
                return False, "打开网址：网址为空"
            webbrowser.open(url)
            return True, f"已用浏览器打开：{url}"
        if node.node_type == "http":
            url = str(node.config.get("url", "")).strip()
            if not url:
                return False, "HTTP 请求：网址为空"
            method = str(node.config.get("method", "GET")).upper()
            body = str(node.config.get("body", ""))
            data = body.encode("utf-8") if body and method == "POST" else None
            req = urlrequest.Request(url, data=data, method=method)
            with urlrequest.urlopen(req, timeout=5) as response:
                return True, f"HTTP {method} {url} → {response.status}"
        if node.node_type == "beep":
            if sys.platform != "win32":
                return False, "蜂鸣只支持 Windows"
            import winsound

            frequency = max(37, min(32767, int(node.config.get("frequency", 880))))
            duration = max(10, int(node.config.get("ms", 400)))
            winsound.Beep(frequency, duration)
            return True, f"已蜂鸣 {frequency} Hz · {duration} ms"
    except Exception as exc:  # 动作失败不应该打断整个界面
        return False, f"执行失败：{exc}"
    return False, "未知节点"
