"""行为树画布：节点绘制、拖动、连线、选中与删除。"""

from __future__ import annotations

import math
import tkinter as tk
from typing import Any, Callable, Optional

from PIL import Image, ImageDraw, ImageTk

from ctk_kit import Frame, tokens as T
from ctk_kit.fonts import get_font, measure_text

from tree_model import CATEGORY_COLORS, Node, TreeModel

#: 节点尺寸（逻辑像素）与圆角。
NODE_W = 168
NODE_H = 64
NODE_RADIUS = 12
PORT_R = 6
GRID_STEP = 26

#: 超采样倍数：先画大图再缩小，消除卡片、圆点和连线的锯齿。
_SUPERSAMPLE = 3


def _rgb(color: Any) -> tuple[int, int, int]:
    """把 ``#RRGGBB``（或明暗两色元组）转成 RGB 三元组。"""
    if isinstance(color, (tuple, list)):
        color = color[-1] if color else "#000000"
    text = str(color).lstrip("#")
    if len(text) not in (6, 8):
        return (255, 255, 255)
    return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))


def _curve_points(
    sx: float, sy: float, ex: float, ey: float
) -> list[tuple[float, float]]:
    """父节点底部到子节点顶部的连线路径：能上下错开就画三次贝塞尔。"""
    if ey <= sy + 4:
        return [(sx, sy), (ex, ey)]
    mid = (ey - sy) / 2
    p0, p1, p2, p3 = (sx, sy), (sx, sy + mid), (ex, ey - mid), (ex, ey)
    points: list[tuple[float, float]] = []
    steps = 28
    for index in range(steps + 1):
        t = index / steps
        u = 1 - t
        points.append(
            (
                u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
            )
        )
    return points


def _dash_segments(
    points: list[tuple[float, float]], on: float, off: float
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """按长度把折线切成实线段。"""
    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    drawing = True
    remaining = on
    x0, y0 = points[0]
    for x1, y1 in points[1:]:
        length = math.hypot(x1 - x0, y1 - y0)
        if length <= 0:
            continue
        done = 0.0
        while done < length:
            step = min(remaining, length - done)
            start = (x0 + (x1 - x0) * done / length, y0 + (y1 - y0) * done / length)
            done += step
            end = (x0 + (x1 - x0) * done / length, y0 + (y1 - y0) * done / length)
            if drawing:
                segments.append((start, end))
            remaining -= step
            if remaining <= 1e-6:
                drawing = not drawing
                remaining = on if drawing else off
        x0, y0 = x1, y1
    return segments


def _aa_polyline(
    points: list[tuple[float, float]],
    color: Any,
    width: float,
    *,
    arrow: bool = False,
    dash: Optional[tuple[int, int]] = None,
) -> tuple[ImageTk.PhotoImage, float, float]:
    """把折线画进透明图并缩小，返回 ``(图片, 左上角 x, 左上角 y)``。"""
    pad = 12.0 + width * 2
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    left = min(xs) - pad
    top = min(ys) - pad
    size_w = max(2, int(round(max(xs) + pad - left)))
    size_h = max(2, int(round(max(ys) + pad - top)))
    big = Image.new(
        "RGBA", (size_w * _SUPERSAMPLE, size_h * _SUPERSAMPLE), (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(big)
    fill = (*_rgb(color), 255)
    line_width = max(1, round(width * _SUPERSAMPLE))
    local = [
        ((x - left) * _SUPERSAMPLE, (y - top) * _SUPERSAMPLE) for x, y in points
    ]

    if dash is not None:
        on = dash[0] * _SUPERSAMPLE
        off = dash[1] * _SUPERSAMPLE
        for start, end in _dash_segments(local, on, off):
            draw.line([start, end], fill=fill, width=line_width)
    elif len(local) > 2:
        draw.line(local, fill=fill, width=line_width, joint="curve")
    else:
        draw.line(local, fill=fill, width=line_width)

    if arrow and len(local) >= 2:
        (px, py), (qx, qy) = local[-2], local[-1]
        dx, dy = qx - px, qy - py
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        head = 9.0 * _SUPERSAMPLE
        half = 4.5 * _SUPERSAMPLE
        base_x, base_y = qx - ux * head, qy - uy * head
        draw.polygon(
            [
                (qx, qy),
                (base_x - uy * half, base_y + ux * half),
                (base_x + uy * half, base_y - ux * half),
            ],
            fill=fill,
        )

    image = big.resize((size_w, size_h), Image.LANCZOS)
    return ImageTk.PhotoImage(image), left, top



def _ellipsize(text: str, max_width: float, font) -> str:
    """超出宽度就截断加省略号，避免文字溢出节点卡片。"""
    if measure_text(text, font) <= max_width:
        return text
    result = text
    while result and measure_text(result + "…", font) > max_width:
        result = result[:-1]
    return result + "…"


class TreeCanvas(Frame):
    """左边距、节点卡片、贝塞尔连线都在一块 tk.Canvas 上画。"""

    def __init__(
        self,
        master: tk.Misc,
        model: TreeModel,
        on_select: Optional[Callable[[Optional[str]], None]] = None,
        on_change: Optional[Callable[[], None]] = None,
        on_message: Optional[Callable[[str], None]] = None,
        on_notice: Optional[Callable[[str], None]] = None,
    ) -> None:
        # 原生 tk.Canvas 是矩形窗口，放在圆角 Frame 里会盖掉四个圆角，
        # 因此画布容器保持直角，避免四角出现缺口。
        super().__init__(master, fg_color=T.COLOR_INPUT, corner_radius=0)
        self.model = model
        self._on_select = on_select
        self._on_change = on_change
        self._on_message = on_message
        self._on_notice = on_notice or on_message

        self._selected: Optional[str] = None
        self._active: Optional[str] = None
        self._drag: Optional[tuple[str, float, float]] = None
        self._connecting: Optional[str] = None
        self._cursor = (0.0, 0.0)
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._pan_start: Optional[tuple[float, float, float, float]] = None
        # 抗锯齿绘制得到的图片要留引用，否则被回收后画布上的图会消失。
        self._node_cache: dict[tuple, ImageTk.PhotoImage] = {}
        self._port_cache: dict[tuple, tuple[ImageTk.PhotoImage, float]] = {}
        self._link_cache: dict[tuple, tuple[ImageTk.PhotoImage, float, float]] = {}
        self._transient_photos: list[ImageTk.PhotoImage] = []

        self.canvas = tk.Canvas(
            self,
            bg=T.COLOR_INPUT,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_motion)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        for button in (2, 3):
            self.canvas.bind(f"<Button-{button}>", self._on_pan_begin)
            self.canvas.bind(f"<B{button}-Motion>", self._on_pan_move)
            self.canvas.bind(f"<ButtonRelease-{button}>", self._on_pan_end)
        self.canvas.bind("<Delete>", lambda _event: self.delete_selected())
        self.canvas.bind("<Configure>", lambda _event: self.redraw())
        self.redraw()

    # —— 对外接口 ——
    @property
    def selected(self) -> Optional[str]:
        return self._selected

    @property
    def zoom(self) -> float:
        return self._zoom

    def reset_view(self) -> None:
        """缩放回 100%，视角回到原点。"""
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self.redraw()

    def _scale(self) -> float:
        """一个世界单位画到画布上的像素数（含窗口 DPI 缩放）。"""
        return self._get_widget_scaling() * self._zoom

    def _view_x(self, x: float) -> float:
        return x * self._zoom + self._pan_x

    def _view_y(self, y: float) -> float:
        return y * self._zoom + self._pan_y

    def _world_x(self, x: float) -> float:
        return (x - self._pan_x) / self._zoom

    def _world_y(self, y: float) -> float:
        return (y - self._pan_y) / self._zoom

    def set_model(self, model: TreeModel) -> None:
        """换一棵树（读取示例后调用）。"""
        self.model = model
        self._selected = None
        self._active = None
        self._drag = None
        self._connecting = None
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self.redraw()
        if self._on_select:
            self._on_select(None)

    def add_node(self, node_type: str) -> Node:
        """在当前视角中间放一个新节点，并选中它。"""
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width <= 20:
            width = 640
        if height <= 20:
            height = 520
        count = len(self.model.nodes)
        x = self._world_x(width / 2) + (count % 3 - 1) * 40
        y = self._world_y(height / 2) - 120 + (count % 5) * 96
        node = self.model.add(node_type, round(x), round(y))
        self.select(node.node_id)
        if self._on_change:
            self._on_change()
        return node

    def select(self, node_id: Optional[str]) -> None:
        self._selected = node_id
        self.redraw()
        if self._on_select:
            self._on_select(node_id)

    def delete_selected(self) -> None:
        if self._selected is None:
            self._notice("请先选中一个节点")
            return
        node = self.model.nodes.get(self._selected)
        if node is None:
            return
        if not node.spec.removable:
            self._notice("开始节点不可删除")
            return
        self.model.remove(node.node_id)
        self._message(f"已删除「{node.spec.label}」")
        self.select(None)
        if self._on_change:
            self._on_change()

    def set_active(self, node_id: Optional[str]) -> None:
        """执行时高亮当前节点。"""
        self._active = node_id
        self.redraw()

    def redraw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        self._transient_photos = []
        self._draw_grid()
        for node in self.model.nodes.values():
            self._draw_node(node)
        for parent_id, child_id in self.model.links:
            self._draw_link(parent_id, child_id)
        if self._connecting:
            parent = self.model.nodes.get(self._connecting)
            if parent is not None:
                sx = self._view_x(parent.x)
                sy = self._view_y(parent.y + NODE_H / 2)
                self._draw_aa_line(
                    [(sx, sy), self._cursor], T.COLOR_ACCENT, 2, dash=(5, 4)
                )
        # 端口最后画，连线的箭头会被圆点盖住，边缘更干净。
        for node in self.model.nodes.values():
            self._draw_ports(node)

    # —— 绘制 ——
    def _draw_grid(self) -> None:
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        step = max(1, round(GRID_STEP * self._scale()))
        offset_x = self._pan_x % step
        offset_y = self._pan_y % step
        x = offset_x
        while x < width:
            self.canvas.create_line(x, 0, x, height, fill=T.COLOR_BORDER, tags=("grid",))
            x += step
        y = offset_y
        while y < height:
            self.canvas.create_line(0, y, width, y, fill=T.COLOR_BORDER, tags=("grid",))
            y += step
        self.canvas.tag_lower("grid")

    def _pan_to(self, pan_x: float, pan_y: float) -> None:
        """平移视角：整体挪动已有图元，只重画网格，避免重建抗锯齿图片。"""
        dx = pan_x - self._pan_x
        dy = pan_y - self._pan_y
        self._pan_x = pan_x
        self._pan_y = pan_y
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            return
        self.canvas.delete("grid")
        self.canvas.move("all", dx, dy)
        self._draw_grid()

    def _draw_aa_line(
        self,
        points: list[tuple[float, float]],
        color: Any,
        width: float,
        *,
        arrow: bool = False,
        dash: Optional[tuple[int, int]] = None,
    ) -> None:
        """用超采样透明图抗锯齿地画一条线。"""
        photo, left, top = _aa_polyline(points, color, width, arrow=arrow, dash=dash)
        self._transient_photos.append(photo)
        self.canvas.create_image(left, top, anchor="nw", image=photo)

    def _draw_link(self, parent_id: str, child_id: str) -> None:
        parent = self.model.nodes.get(parent_id)
        child = self.model.nodes.get(child_id)
        if parent is None or child is None:
            return
        sx = self._view_x(parent.x)
        sy = self._view_y(parent.y + NODE_H / 2)
        ex = self._view_x(child.x)
        ey = self._view_y(child.y - NODE_H / 2)

        # 按世界坐标缓存：平移视角时线条内容不变，只是整体位移。
        key = (
            round(parent.x, 1), round(parent.y, 1),
            round(child.x, 1), round(child.y, 1),
            round(self._scale(), 3),
        )
        cached = self._link_cache.get(key)
        if cached is None:
            photo, left, top = _aa_polyline(
                _curve_points(sx, sy, ex, ey), T.COLOR_MUTED, 2, arrow=True
            )
            # 当前这一帧的图片仍由 _transient_photos 持有，淘汰旧缓存是安全的。
            if len(self._link_cache) > 400:
                self._link_cache.clear()
            self._link_cache[key] = (photo, left, top, sx, sy)
        else:
            photo, left, top, base_x, base_y = cached
            left += sx - base_x
            top += sy - base_y
        self._transient_photos.append(photo)
        self.canvas.create_image(left, top, anchor="nw", image=photo)

    def _node_photo(
        self, bar_color: Any, outline: Any, line_width: int
    ) -> ImageTk.PhotoImage:
        """卡片底图：圆角、描边、分类色条，都是抗锯齿的。"""
        scale = self._scale()
        key = ("node", round(scale, 3), str(bar_color), str(outline), line_width)
        cached = self._node_cache.get(key)
        if cached is not None:
            return cached

        width = max(4, round(NODE_W * scale))
        height = max(4, round(NODE_H * scale))
        stroke = max(1, round(line_width * scale))
        big_w, big_h = width * _SUPERSAMPLE, height * _SUPERSAMPLE
        big = Image.new("RGBA", (big_w, big_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(big)
        edge = stroke * _SUPERSAMPLE / 2
        draw.rounded_rectangle(
            (edge, edge, big_w - 1 - edge, big_h - 1 - edge),
            radius=max(2, NODE_RADIUS * scale * _SUPERSAMPLE),
            fill=(*_rgb(T.COLOR_CARD), 255),
            outline=(*_rgb(outline), 255),
            width=stroke * _SUPERSAMPLE,
        )
        bar_left = round(10 * scale) * _SUPERSAMPLE
        bar_right = max(bar_left + _SUPERSAMPLE, round(14 * scale) * _SUPERSAMPLE)
        bar_top = round(12 * scale) * _SUPERSAMPLE
        bar_bottom = max(bar_top + _SUPERSAMPLE, (height - round(12 * scale)) * _SUPERSAMPLE)
        draw.rectangle(
            (bar_left, bar_top, bar_right, bar_bottom),
            fill=(*_rgb(bar_color), 255),
        )

        photo = ImageTk.PhotoImage(big.resize((width, height), Image.LANCZOS))
        self._node_cache[key] = photo
        return photo

    def _port_photo(self) -> tuple[ImageTk.PhotoImage, float]:
        """端口圆点：同样超采样绘制，所有节点共用一张图。"""
        scale = self._scale()
        key = ("port", round(scale, 3))
        cached = self._port_cache.get(key)
        if cached is not None:
            return cached

        radius = max(2.0, PORT_R * scale)
        stroke = max(1, round(2 * scale))
        size = int(round(radius * 2 + stroke + 2))
        big = Image.new(
            "RGBA", (size * _SUPERSAMPLE, size * _SUPERSAMPLE), (0, 0, 0, 0)
        )
        draw = ImageDraw.Draw(big)
        inset = stroke * _SUPERSAMPLE / 2
        draw.ellipse(
            (inset, inset, size * _SUPERSAMPLE - 1 - inset, size * _SUPERSAMPLE - 1 - inset),
            fill=(*_rgb(T.COLOR_INPUT), 255),
            outline=(*_rgb(T.COLOR_BORDER_STRONG), 255),
            width=stroke * _SUPERSAMPLE,
        )
        photo = ImageTk.PhotoImage(
            big.resize((size, size), Image.LANCZOS)
        )
        result = (photo, size / 2)
        self._port_cache[key] = result
        return result

    def _draw_node(self, node: Node) -> None:
        scale = self._scale()
        width = NODE_W * scale
        height = NODE_H * scale
        center_x = self._view_x(node.x)
        center_y = self._view_y(node.y)
        x1 = center_x - width / 2
        y1 = center_y - height / 2

        if node.node_id == self._active:
            outline, line_width = T.COLOR_SUCCESS, 3
        elif node.node_id == self._selected:
            outline, line_width = T.COLOR_ACCENT, 2
        else:
            outline, line_width = T.COLOR_BORDER_STRONG, 1

        bar_color = CATEGORY_COLORS.get(node.spec.category, T.COLOR_ACCENT)
        photo = self._node_photo(bar_color, outline, line_width)
        self.canvas.create_image(
            x1, y1, anchor="nw", image=photo,
            tags=(f"nodeid:{node.node_id}",),
        )
        self.canvas.create_text(
            x1 + 26 * scale, y1 + 21 * scale,
            text=node.spec.label,
            anchor="w",
            fill=T.COLOR_TEXT,
            font=get_font((T.FONT_NAME, max(8, round(13 * self._zoom)))),
            tags=(f"nodeid:{node.node_id}",),
        )
        small = get_font((T.FONT_NAME, max(8, round(12 * self._zoom))))
        summary = _ellipsize(node.summary(), width - 36 * scale, small)
        self.canvas.create_text(
            x1 + 26 * scale, y1 + 43 * scale,
            text=summary,
            anchor="w",
            fill=T.COLOR_MUTED,
            font=small,
            tags=(f"nodeid:{node.node_id}",),
        )

    def _draw_ports(self, node: Node) -> None:
        """输入 / 输出圆点单独画，保留 ``in:`` / ``out:`` 标签供拖线命中。"""
        photo, _radius = self._port_photo()
        center_x = self._view_x(node.x)
        top = self._view_y(node.y - NODE_H / 2)
        bottom = self._view_y(node.y + NODE_H / 2)
        if node.node_type != "start":
            self.canvas.create_image(
                center_x, top, image=photo, anchor="center",
                tags=(f"nodeid:{node.node_id}", f"in:{node.node_id}"),
            )
        self.canvas.create_image(
            center_x, bottom, image=photo, anchor="center",
            tags=(f"nodeid:{node.node_id}", f"out:{node.node_id}"),
        )

    # —— 交互 ——
    def _tags_at(self, x: float, y: float) -> tuple[str, ...]:
        item = self.canvas.find_withtag("current")
        if not item:
            return ()
        return tuple(self.canvas.gettags(item[0]))

    def _node_at(self, x: float, y: float) -> Optional[Node]:
        world_x = self._world_x(x)
        world_y = self._world_y(y)
        for node in reversed(list(self.model.nodes.values())):
            # 上下多算一个端口的半径，拖到圆点上也能命中。
            if (
                abs(world_x - node.x) <= NODE_W / 2
                and abs(world_y - node.y) <= NODE_H / 2 + PORT_R + 2
            ):
                return node
        return None

    def _on_press(self, event: tk.Event) -> None:
        self.canvas.focus_set()
        tags = self._tags_at(event.x, event.y)
        node_id = next((tag[7:] for tag in tags if tag.startswith("nodeid:")), None)
        out_id = next((tag[4:] for tag in tags if tag.startswith("out:")), None)

        if out_id is not None:
            self._connecting = out_id
            self._cursor = (event.x, event.y)
            self.redraw()
            return
        if node_id is not None:
            node = self.model.nodes.get(node_id)
            if node is not None:
                offset_x = self._world_x(event.x) - node.x
                offset_y = self._world_y(event.y) - node.y
                self._drag = (node_id, offset_x, offset_y)
                self.select(node_id)
            return
        self._drag = None
        self._connecting = None
        self.select(None)
        # 空白处拖动 = 平移视角
        self._pan_start = (event.x, event.y, self._pan_x, self._pan_y)
        self.canvas.configure(cursor="fleur")

    def _on_motion(self, event: tk.Event) -> None:
        if self._drag is not None:
            node_id, offset_x, offset_y = self._drag
            node = self.model.nodes.get(node_id)
            if node is not None:
                node.x = round((self._world_x(event.x) - offset_x) / 10) * 10
                node.y = round((self._world_y(event.y) - offset_y) / 10) * 10
                self.redraw()
        elif self._connecting is not None:
            self._cursor = (event.x, event.y)
            self.redraw()
        elif self._pan_start is not None:
            start_x, start_y, pan_x, pan_y = self._pan_start
            self._pan_to(pan_x + event.x - start_x, pan_y + event.y - start_y)

    def _on_release(self, event: tk.Event) -> None:
        if self._connecting is not None:
            parent_id = self._connecting
            self._connecting = None
            target = self._node_at(event.x, event.y)
            if target is not None and target.node_id != parent_id:
                ok, reason = self.model.connect(parent_id, target.node_id)
                if ok:
                    self._message(f"已连接：{self.model.nodes[parent_id].spec.label} → {target.spec.label}")
                    if self._on_change:
                        self._on_change()
                else:
                    self._message(reason)
            self.redraw()
            return
        if self._drag is not None:
            self._drag = None
            if self._on_change:
                self._on_change()
            return
        if self._pan_start is not None:
            self._pan_start = None
            self.canvas.configure(cursor="")

    def _on_wheel(self, event: tk.Event) -> str:
        """滚轮以鼠标为中心缩放画布。"""
        delta = getattr(event, "delta", 0)
        if not delta:
            return "break"
        factor = 1.12 if delta > 0 else 1 / 1.12
        new_zoom = min(max(self._zoom * factor, 0.4), 2.4)
        if abs(new_zoom - self._zoom) < 1e-4:
            return "break"
        world_x = self._world_x(event.x)
        world_y = self._world_y(event.y)
        self._zoom = new_zoom
        self._pan_x = event.x - world_x * new_zoom
        self._pan_y = event.y - world_y * new_zoom
        self.redraw()
        return "break"

    def _on_pan_begin(self, event: tk.Event) -> str:
        """中键 / 右键按住也能平移。"""
        self._pan_start = (event.x, event.y, self._pan_x, self._pan_y)
        self.canvas.configure(cursor="fleur")
        return "break"

    def _on_pan_move(self, event: tk.Event) -> str:
        if self._pan_start is None:
            return "break"
        start_x, start_y, pan_x, pan_y = self._pan_start
        self._pan_to(pan_x + event.x - start_x, pan_y + event.y - start_y)
        return "break"

    def _on_pan_end(self, _event: tk.Event) -> str:
        self._pan_start = None
        self.canvas.configure(cursor="")
        return "break"

    def _on_double_click(self, event: tk.Event) -> None:
        """双击空白处复位视图。"""
        if self._node_at(event.x, event.y) is None:
            self.reset_view()

    def _message(self, text: str) -> None:
        if self._on_message:
            self._on_message(text)

    def _notice(self, text: str) -> None:
        """操作提醒：走窗口提示条，不写执行日志。"""
        if self._on_notice:
            self._on_notice(text)
