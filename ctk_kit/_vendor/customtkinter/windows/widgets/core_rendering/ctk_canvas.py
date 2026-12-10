import tkinter
import sys
from typing import Union, Tuple, List

from . import rect_image


class CTkCanvas(tkinter.Canvas):
    """
    Canvas with additional functionality to draw antialiased circles on Windows/Linux.

    Call .init_font_character_mapping() at program start to load the correct character
    dictionary according to the operating system. Characters (circle sizes) are optimised
    to look best for rendering CustomTkinter shapes on the different operating systems.

    - .create_aa_circle() creates antialiased circle and returns int identifier.
    - .coords() is modified to support the aa-circle shapes correctly like you would expect.
    - .itemconfig() is also modified to support aa-cricle shapes.

    The aa-circles are created by choosing a character from the custom created and loaded
    font 'CustomTkinter_shapes_font'. It contains circle shapes with different sizes filling
    either the whole character space or just pert of it (characters A to R). Circles with a smaller
    radius need a smaller circle character to look correct when rendered on the canvas.

    For an optimal result, the draw-engine creates two aa-circles on top of each other, while
    one is rotated by 90 degrees. This helps to make the circle look more symetric, which is
    not can be a problem when using only a single circle character.
    """

    radius_to_char_fine: dict = None  # dict to map radius to font circle character

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aa_circle_canvas_ids = set()
        # tag -> 图元 id 列表缓存；增删图元时整体失效，省掉重复的 find_withtag 调用。
        self._tag_cache = {}
        # (图元 id, 属性名) -> 上次设置的值；重复绘制时值没变就不发 Tcl 命令。
        self._itemconfig_cache = {}
        # 图片圆角矩形：几何、当前填充 / 描边色、图元 id 与最近一次生成的缓存键。
        self._rect_geometry = None
        self._rect_image_id = None
        self._rect_image_key = None
        self._rect_photo = None
        self._rect_fill = "#000000"
        self._rect_outline = None
        # 3-slice / 9-slice：图元 id 与保活的 PhotoImage。
        self._rect_slice_items = {}
        self._rect_slice_kind = ""
        self._rect_slice_photos = []
        # 九宫格（大控件）：1 个直角矩形 + 4 条边线 + 4 张角图。
        self._rect_rect_id = None
        self._rect_corner_ids = {}
        self._rect_corner_photos = None
        self._rect_line_ids = {}

    def _create(self, itemType, args, kw):
        self._tag_cache.clear()
        return super()._create(itemType, args, kw)

    def delete(self, *args):
        self._tag_cache.clear()
        self._itemconfig_cache.clear()
        return super().delete(*args)

    def _ids_for_tag(self, tag):
        """返回 tag 对应的图元 id 元组，带缓存。"""
        ids = self._tag_cache.get(tag)
        if ids is None:
            ids = tuple(self.find_withtag(tag))
            self._tag_cache[tag] = ids
        return ids

    def configure(self, *args, **kwargs):
        """跳过未变化的 bg，减少控件重绘时的 Tcl 调用。"""
        if not args and "bg" in kwargs:
            bg = kwargs["bg"]
            if bg == getattr(self, "_last_bg_color", None):
                kwargs = {key: value for key, value in kwargs.items() if key != "bg"}
                if not kwargs:
                    return None
            else:
                self._last_bg_color = bg
        return super().configure(*args, **kwargs)

    @classmethod
    def init_font_character_mapping(cls):
        """ optimizations made for Windows 10, 11 only """

        radius_to_char_warped = {19: 'B', 18: 'B', 17: 'B', 16: 'B', 15: 'B', 14: 'B', 13: 'B', 12: 'B', 11: 'B',
                                 10: 'B',
                                 9: 'C', 8: 'D', 7: 'C', 6: 'E', 5: 'F', 4: 'G', 3: 'H', 2: 'H', 1: 'H', 0: 'A'}

        radius_to_char_fine_windows_10 = {19: 'A', 18: 'A', 17: 'B', 16: 'B', 15: 'B', 14: 'B', 13: 'C', 12: 'C',
                                          11: 'C', 10: 'C',
                                          9: 'D', 8: 'D', 7: 'D', 6: 'C', 5: 'D', 4: 'G', 3: 'G', 2: 'H', 1: 'H',
                                          0: 'A'}

        radius_to_char_fine_windows_11 = {19: 'A', 18: 'A', 17: 'B', 16: 'B', 15: 'B', 14: 'B', 13: 'C', 12: 'C',
                                          11: 'D', 10: 'D',
                                          9: 'E', 8: 'F', 7: 'C', 6: 'I', 5: 'E', 4: 'G', 3: 'P', 2: 'R', 1: 'R',
                                          0: 'A'}

        radius_to_char_fine_linux = {19: 'A', 18: 'A', 17: 'B', 16: 'B', 15: 'B', 14: 'B', 13: 'F', 12: 'C',
                                          11: 'F', 10: 'C',
                                          9: 'D', 8: 'G', 7: 'D', 6: 'F', 5: 'D', 4: 'G', 3: 'M', 2: 'H', 1: 'H',
                                          0: 'A'}

        if sys.platform.startswith("win"):
            if sys.getwindowsversion().build > 20000:  # Windows 11
                cls.radius_to_char_fine = radius_to_char_fine_windows_11
            else:  # < Windows 11
                cls.radius_to_char_fine = radius_to_char_fine_windows_10
        elif sys.platform.startswith("linux"):  # Optimized on Kali Linux
            cls.radius_to_char_fine = radius_to_char_fine_linux
        else:
            cls.radius_to_char_fine = radius_to_char_fine_windows_10

    def _get_char_from_radius(self, radius: int) -> str:
        if radius >= 20:
            return "A"
        else:
            return self.radius_to_char_fine[radius]

    def create_aa_circle(self, x_pos: int, y_pos: int, radius: int, angle: int = 0, fill: str = "white",
                         tags: Union[str, Tuple[str, ...]] = "", anchor: str = tkinter.CENTER) -> int:
        # create a circle with a font element
        if isinstance(tags, str):
            tags = (tags,)
        # 标记 tag 直接在创建时带上，省掉一次 addtag_withtag 的 Tcl 调用。
        all_tags = tuple(tags) + ("ctk_aa_circle_font_element",) if tags else ("ctk_aa_circle_font_element",)
        circle_1 = self.create_text(x_pos, y_pos, text=self._get_char_from_radius(radius), anchor=anchor, fill=fill,
                                    font=("CustomTkinter_shapes_font", -radius * 2), tags=all_tags, angle=angle)
        self._aa_circle_canvas_ids.add(circle_1)

        return circle_1

    # ---- 图片圆角矩形 ----
    def draw_rect_image(self, width: float, height: float, corner_radius: float, border_width: float) -> None:
        """记录圆角矩形几何；颜色由 :meth:`set_rect_colors` 传入后生成图片。"""
        self._rect_geometry = (width, height, corner_radius, border_width)
        self._refresh_rect_image()

    def set_rect_colors(self, fill=None, outline=None) -> None:
        """换填充 / 描边色；值没变时不会重新渲染图片。"""
        if fill is not None:
            self._rect_fill = fill
        if outline is not None:
            self._rect_outline = outline
        self._refresh_rect_image()

    def _refresh_rect_image(self) -> None:
        """按当前几何与颜色生成 / 复用图片，并更新（或创建）图片图元。"""
        geometry = self._rect_geometry
        if geometry is None:
            return
        width, height, corner_radius, border_width = geometry
        # 九宫格的边线在缩放场景里和角图对不齐（canvas 实际尺寸比 _draw 传的几何大 1-2px），
        # 会出现"某些卡片左边有边框、右边没有"的花边；只有整页级超大容器才值得用它，
        # 普通卡片一律整图，边缘最稳。
        if corner_radius >= 6 and width * height > 4_000_000:
            self._refresh_rect_nine()
            return
        key, photo = rect_image.rect_photo(*geometry, self._rect_fill, self._rect_outline)
        if photo is None or key == self._rect_image_key:
            return
        self._clear_rect_nine()
        created = self._rect_image_id is None
        if created:
            self._rect_image_id = self.create_image(
                0, 0, anchor="nw", image=photo,
                tags=("rect_image", "inner_parts", "border_parts"),
            )
        else:
            self.itemconfigure(self._rect_image_id, image=photo)
        self._rect_image_key = key
        self._rect_photo = photo  # Tk 不持有引用，必须自己保活
        if created:
            # 只在建图元时排一次层：图片在背景四角之上、文字之下。
            # 之后换颜色只换图片，图元 id 不变，层序不用再动。
            self.tag_lower(self._rect_image_id)
            self.tag_lower("background_parts")
            self.tag_raise("ctk_button_text")

    def _sync_rect_lines(self, width: float, height: float, color: str) -> None:
        """九宫格的四条直边：位置按半像素对齐，角图会盖住两端。"""
        edges = {
            "top": (0, 0.5, width, 0.5),
            "bottom": (0, height - 0.5, width, height - 0.5),
            "left": (0.5, 0, 0.5, height),
            "right": (width - 0.5, 0, width - 0.5, height),
        }
        for name, coords in edges.items():
            item = self._rect_line_ids.get(name)
            if item is None:
                if not color:
                    continue
                item = self.create_line(*coords, fill=color, width=1, tags=("rect_image", "border_parts"))
                self._rect_line_ids[name] = item
            else:
                self.coords(item, *coords)
                if color:
                    self.itemconfigure(item, fill=color, width=1)
                    self.tag_raise(item)
                else:
                    self.itemconfigure(item, state="hidden")

    def _clear_rect_nine(self) -> None:
        """清掉九宫格图元（切回整图时用）。"""
        if self._rect_rect_id is not None:
            self.delete(self._rect_rect_id)
            self._rect_rect_id = None
        for item in self._rect_corner_ids.values():
            self.delete(item)
        self._rect_corner_ids = {}
        for item in self._rect_line_ids.values():
            self.delete(item)
        self._rect_line_ids = {}
        self._rect_corner_photos = None

    def _refresh_rect_nine(self) -> None:
        """大控件：1 个直角矩形 + 4 张角图盖住尖角，只渲染 4 张小角图。"""
        geometry = self._rect_geometry
        if geometry is None:
            return
        width, height, radius, border = geometry
        # canvas 用 place(relwidth=1) 撑满控件，实际尺寸可能比 _draw 传进来的几何大 1-2px；
        # 右 / 下两条边线必须按实际尺寸画，否则落在画布外面看不到。
        width = max(width, self.winfo_width())
        height = max(height, self.winfo_height())
        fill, outline = self._rect_fill, self._rect_outline
        bg = self.cget("bg")
        photos = rect_image.corner_photos(radius, fill, outline, border, bg)
        if not photos:
            return
        # 整图与九宫格互斥，留下任一种都会两层叠着
        if self._rect_image_id is not None:
            self.delete(self._rect_image_id)
            self._rect_image_id = None
            self._rect_image_key = None
        rect_id = self._rect_rect_id
        if rect_id is None:
            # 直角矩形不带 outline：Tk 的矩形描边盖不到圆角，还会在右 / 下多出一条线，
            # 边框改由四条 line 画，位置精确到半像素。
            rect_id = self.create_rectangle(
                0, 0, width, height,
                fill=fill or "#000000",
                outline="",
                width=0,
                tags=("rect_image", "inner_parts"),
            )
            self._rect_rect_id = rect_id
        else:
            self.coords(rect_id, 0, 0, width, height)
            self.itemconfigure(rect_id, fill=fill or "#000000", outline="", width=0)
        self._sync_rect_lines(width, height, outline if (border > 0 and outline) else "")
        r = max(1, int(round(radius)))
        corners = {
            "tl": (0, 0),
            "tr": (max(0, width - r), 0),
            "bl": (0, max(0, height - r)),
            "br": (max(0, width - r), max(0, height - r)),
        }
        for name, (x, y) in corners.items():
            item = self._rect_corner_ids.get(name)
            if item is None:
                item = self.create_image(
                    x, y, anchor="nw", image=photos[name],
                    tags=("rect_image", "inner_parts", "border_parts"),
                )
                self._rect_corner_ids[name] = item
            else:
                self.coords(item, x, y)
                self.itemconfigure(item, image=photos[name])
        self._rect_corner_photos = photos
        self.tag_lower(rect_id)
        for item in self._rect_line_ids.values():
            self.tag_raise(item)
        for item in self._rect_corner_ids.values():
            self.tag_raise(item)
        self.tag_raise("ctk_button_text")

    def _refresh_rect_slice(self) -> None:
        """大扁控件分块画：扁长的左右两端 + 中间矩形（3 份），大卡片四角 + 四边 + 中心（9 份）。

        只渲染小图（端头 / 角），中间是纯色矩形，所以尺寸再大也不慢。
        """
        width, height, radius, border = self._rect_geometry
        fill, outline = self._rect_fill, self._rect_outline
        kind = "nine" if (height > 3 * radius and border == 0) else "three"
        if kind != self._rect_slice_kind:
            self._clear_rect_slice()
            self._rect_slice_kind = kind

        if kind == "three":
            self._rect_slice_photos = []
            for name, x, part in (("left", 0, "left"), ("right", width - radius, "right")):
                key, photo = rect_image.part_photo(radius, height, radius, fill, outline, border, part, full_height=height)
                if photo is None:
                    return
                item = self._rect_slice_items.get(name)
                if item is None:
                    item = self.create_image(0, 0, anchor="nw", image=photo,
                                             tags=("rect_image", "inner_parts", "border_parts"))
                    self._rect_slice_items[name] = item
                else:
                    self.itemconfigure(item, image=photo)
                self.coords(item, x, 0)
                self._rect_slice_photos.append(photo)
            mid = self._rect_slice_items.get("mid")
            if mid is None:
                mid = self.create_rectangle(radius, 0, width - radius, height, fill=fill,
                                            outline=outline or fill, width=border,
                                            tags=("rect_image", "inner_parts", "border_parts"))
                self._rect_slice_items["mid"] = mid
            else:
                self.coords(mid, radius, 0, width - radius, height)
                self.itemconfigure(mid, fill=fill, outline=outline or fill, width=border)
        else:
            self._rect_slice_photos = []
            corners = {
                "tl": (0, 0), "tr": (width - radius, 0),
                "bl": (0, height - radius), "br": (width - radius, height - radius),
            }
            for name, (x, y) in corners.items():
                key, photo = rect_image.part_photo(radius, radius, radius, fill, outline, border, name)
                if photo is None:
                    return
                item = self._rect_slice_items.get(name)
                if item is None:
                    item = self.create_image(0, 0, anchor="nw", image=photo,
                                             tags=("rect_image", "inner_parts", "border_parts"))
                    self._rect_slice_items[name] = item
                else:
                    self.itemconfigure(item, image=photo)
                self.coords(item, x, y)
                self._rect_slice_photos.append(photo)
            boxes = {
                "top": (radius, 0, width - radius, radius),
                "bottom": (radius, height - radius, width - radius, height),
                "left": (0, radius, radius, height - radius),
                "right": (width - radius, radius, width, height - radius),
                "center": (radius, radius, width - radius, height - radius),
            }
            for name, box in boxes.items():
                item = self._rect_slice_items.get(name)
                if item is None:
                    item = self.create_rectangle(*box, fill=fill, outline=fill, width=0,
                                                 tags=("rect_image", "inner_parts", "border_parts"))
                    self._rect_slice_items[name] = item
                else:
                    self.coords(item, *box)
                    self.itemconfigure(item, fill=fill, outline=fill, width=0)

        if not getattr(self, "_rect_slice_sorted", False):
            self._rect_slice_sorted = True
            self.tag_lower("rect_image")
            self.tag_lower("background_parts")
            self.tag_raise("ctk_button_text")

    def _clear_rect_slice(self) -> None:
        for item in self._rect_slice_items.values():
            try:
                self.delete(item)
            except Exception:  # noqa: BLE001 - 窗口销毁途中
                pass
        self._rect_slice_items = {}
        self._rect_slice_photos = []
        self._rect_slice_sorted = False

    def coords(self, tag_or_id, *args) -> List[float]:

        if type(tag_or_id) == str:
            ids = self._ids_for_tag(tag_or_id)
            if ids and ids[0] in self._aa_circle_canvas_ids:
                coords_id = ids[0]  # take the lowest id for the given tag
                coords = super().coords(coords_id, *args[:2])

                if len(args) == 3:
                    super().itemconfigure(coords_id, font=("CustomTkinter_shapes_font", -int(args[2]) * 2), text=self._get_char_from_radius(args[2]))
            else:
                coords = super().coords(tag_or_id, *args)

        elif type(tag_or_id) == int and tag_or_id in self._aa_circle_canvas_ids:
            coords = super().coords(tag_or_id, *args[:2])

            if len(args) == 3:
                super().itemconfigure(tag_or_id, font=("CustomTkinter_shapes_font", -args[2] * 2), text=self._get_char_from_radius(args[2]))

        else:
            coords = super().coords(tag_or_id, *args)

        return coords

    def itemconfig(self, tag_or_id, *args, **kwargs):
        # 图片圆角矩形：inner_parts 只管填充色、border_parts 只管描边色，
        # 两者分开接受，避免后设置的那个把另一层颜色覆盖掉。
        if (self._rect_image_id is not None or self._rect_slice_items or self._rect_rect_id is not None) and isinstance(tag_or_id, str):
            if tag_or_id == "inner_parts":
                self.set_rect_colors(fill=kwargs.get("fill"))
                return
            if tag_or_id == "border_parts":
                self.set_rect_colors(outline=kwargs.get("outline", kwargs.get("fill")))
                return

        kwargs_except_outline = kwargs.copy()
        if "outline" in kwargs_except_outline:
            del kwargs_except_outline["outline"]

        if type(tag_or_id) == int:
            ids = (tag_or_id,)
        else:
            ids = self._ids_for_tag(tag_or_id)

        cache = self._itemconfig_cache
        for configure_id in ids:
            target = kwargs_except_outline if configure_id in self._aa_circle_canvas_ids else kwargs
            if args:  # 位置参数形式（itemconfig(id, "text", "...")）不做去重
                super().itemconfigure(configure_id, *args, **target)
                continue
            changed = False
            for name, value in target.items():
                key = (configure_id, name)
                text = str(value)
                if cache.get(key) != text:
                    cache[key] = text
                    changed = True
            if changed:
                super().itemconfigure(configure_id, **target)

    # 两个入口共用同一套去重逻辑（tkinter 里 itemconfig 只是 itemconfigure 的别名）。
    itemconfigure = itemconfig
