"""ctk-kit —— 面向 CustomTkinter 的轻量界面基件。

统一出口：设计令牌、页面管理、常用组件，以及原样转出的 CustomTkinter 接口。
``ImageViewer`` 依赖 Pillow，首次访问时才导入。
"""

from __future__ import annotations

# 内置 customtkinter：必须尽早挂到 sys.modules，包内绝对导入才会指向这一份。
import sys as _sys

# 高 DPI：Windows 上必须在创建第一个 Tk 窗口之前声明 DPI 感知。
# CTk 把 SetProcessDpiAwareness 放在 Tk 创建之后（CTk.__init__ 里），Windows 会拒绝，
# 于是窗口 map 前后 GetDpiForMonitor 返回值会跳变（125% 屏上 1.25 → 1.0），
# 表现为启动时字体正常、加载完成后整个界面缩小。提前到 import 时设置。
if _sys.platform == "win32":
    try:
        import ctypes as _ctypes

        _ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_DPI_AWARE
    except Exception:  # noqa: BLE001 - 旧系统或宿主已设置过，忽略即可
        pass

from importlib.util import module_from_spec as _module_from_spec
from importlib.util import spec_from_file_location as _spec_from_file_location
from pathlib import Path as _Path

_VENDORED_CTK = _Path(__file__).with_name("_vendor") / "customtkinter" / "__init__.py"
if "customtkinter" not in _sys.modules and _VENDORED_CTK.is_file():
    _spec = _spec_from_file_location(
        "customtkinter",
        _VENDORED_CTK,
        submodule_search_locations=[str(_VENDORED_CTK.parent)],
    )
    _ctk_module = _module_from_spec(_spec)
    _sys.modules["customtkinter"] = _ctk_module
    _spec.loader.exec_module(_ctk_module)

from typing import Any

#: 改版本时同步 ``pyproject.toml``，打包以那份为准。
__version__ = "0.22.0"

# 核心模块以 .pyd 分发，提前 import 以便平台 / Python 版本不符时提示更清楚。
try:  # pragma: no cover - 只在缺二进制时触发
    import importlib as _importlib

    for _core_name in ("win32", "glass", "frost_layer"):
        _importlib.import_module(f"{__name__}.core.{_core_name}")
except ImportError as _exc:  # noqa: BLE001
    import platform as _platform
    import sys as _sys

    _missing = getattr(_exc, "name", "") or ""
    if not _missing.startswith(f"{__name__}.core."):
        # 二进制在但 import 时缺第三方依赖（常见是 Pillow），单独报以免误导。
        raise ImportError(
            f"ctk-kit 缺少依赖：{_missing or '未知模块'}。\n"
            "  试试重装一遍，让 pip 把依赖补齐：\n"
            "  pip install --upgrade --force-reinstall ctk-kit"
        ) from _exc

    raise ImportError(
        "ctk-kit 的核心模块没能加载。\n"
        f"  当前环境：Python {_sys.version.split()[0]} / {_platform.system()} {_platform.machine()}\n"
        "  这些模块以 abi3 二进制发布，需要 Python 3.9+ 且与安装包平台一致（Windows x64）。\n"
        "  如果是在源码仓库里运行，先执行：python -m tools.build_core\n"
        "  缺哪个模块看下面的原始错误。"
    ) from _exc

# 显式转出原生接口（不用 ``*``），让 __all__ 与实际导出对应，也不带入内部模块。
import customtkinter as ctk
from customtkinter import (
    CTk,
    CTkBaseClass,
    CTkCanvas,
    CTkCheckBox,
    CTkComboBox,
    CTkFont,
    CTkImage,
    CTkInputDialog,
    CTkLabel,
    CTkOptionMenu,
    CTkProgressBar,
    CTkRadioButton,
    CTkScrollableFrame,
    CTkScrollbar,
    CTkSegmentedButton,
    CTkSlider,
    CTkSwitch,
    CTkTabview,
    CTkTextbox,
    CTkToplevel,
    get_appearance_mode,
    set_appearance_mode,
    set_default_color_theme,
)

from . import defaults, fonts, sugar, theming, tokens, theme
from .accordion import Accordion, AccordionItem
from .avatar import Avatar
from .badge import Badge, Tag
from .shape import SHAPES, Shape
from .breadcrumb import Breadcrumb
from .calendar import Calendar, DatePicker
from .timepicker import TimeField, TimePicker
from .charts import BarChart, LineChart, PieChart, RadarChart, ScatterChart
from .branding import ICON_PATH, LOGO_PATH, load_logo, set_window_icon
from .buttons import (
    CTkButton,
    DangerButton,
    FlatButton,
    IconButton,
    LinkButton,
    OutlineButton,
    PrimaryButton,
    SecondaryButton,
    SoftButton,
    SplitButton,
)
from .choices import Check, Radio, RadioGroup
from .catalog import component_catalog
from .collapse import Collapsible
from .config_bind import bind_config, unbind_config
from .code_panel import CodePanel
from .color import ColorDialog, ColorPicker
from .context_menu import ContextMenu, attach_edit_menu, attach_menu
from .crud import CrudTable, MenuTarget
# 大写 Alert / Confirm / Prompt 是正式名；小写旧名仅为兼容保留。
from .dialog import (
    Alert,
    ChildWindow,
    Confirm,
    Dialog,
    Prompt,
    alert,
    confirm,
    prompt,
)
from .dropdown import DropField
from .files import DropZone, PathField, has_dnd, pick_path
from .frames import CTkFrame, Frame
from .inputs import (
    CTkEntry,
    Checkbox,
    CompoundEntry,
    FormEntry,
    PasswordEntry,
    ProgressBar,
    Segmented,
    Slider,
    Spinner,
    Switch,
    ToolbarEntry,
    bind_focus_border,
    radio_group,
)
from .layout import (
    Card,
    divider,
    empty_hint,
    FieldLabel,
    HintLabel,
    Label,
    PageHeader,
    Row,
    Scrollable,
    SectionTitle,
    style_scrollable,
    style_scrollbar,
    vertical_divider,
)
from .loading import LoadingOverlay
from .icons import icon, icon_names, icon_path, register_icon, unregister_icon
from .fonts import apply_fonts, common_families, families
from .tokens import font_scale, set_font_family, set_font_scale
from .menubar import MenuBar
from .misc import Progress, RingProgress, SeekBar
from .notify import Notifier, notify
from .page import PageBase
from .page_switcher import PageSwitcher
from .pages import PageRebuilder
from .pagination import Pagination
from .popover import Popover
from .range import RangeSlider
from .scroll_list import LazyList
from .search import SearchBox
from .select import Stepper, TagSelectField, TreeSelectField
from .side_group import SideGroup
from .side_group_bar import SideGroupBar
from .sidebar import SidebarNav
from .sound import SYSTEM_SOUNDS, play_system_sound, sound_names
from .placeholder import Skeleton
from .splitter import Splitter
from .statusbar import StatusBar
from .steps import Steps, Wizard
from .table import Table
from .tree_table import TreeRow, TreeTable
from .tabs import Tabs
from .text import TextArea
from .timeline import Timeline
from .theme import (
    apply_appearance,
    apply_appearance_fast,
    apply_backdrop,
    color_of,
    current_backdrop,
    is_dark,
    recolor_tree,
    repaint_native,
    set_caption_buttons,
    set_titlebar_dark,
    set_window_brush,
)
from .tooltip import Tooltip
from .treeview import TreeView
from .window import App
from .hot import HotApp

# 常用 tkinter 成员一并 re-export，示例里无需再 import tkinter。
from tkinter import Event, Misc, StringVar, Variable  # noqa: F401


__all__ = [
    "Accordion",
    "AccordionItem",
    "Alert",
    "apply_fonts",
    "App",
    "Avatar",
    "Badge",
    "BarChart",
    "Breadcrumb",
    "ctk",
    "CTk",
    "CTkBaseClass",
    "CTkButton",
    "CTkCanvas",
    "CTkCheckBox",
    "CTkComboBox",
    "CTkEntry",
    "CTkFont",
    "CTkFrame",
    "CTkImage",
    "CTkInputDialog",
    "CTkLabel",
    "CTkOptionMenu",
    "CTkProgressBar",
    "CTkRadioButton",
    "CTkScrollableFrame",
    "CTkScrollbar",
    "CTkSegmentedButton",
    "CTkSlider",
    "CTkSwitch",
    "CTkTabview",
    "CTkTextbox",
    "CTkToplevel",
    "Calendar",
    "Card",
    "Checkbox",
    "Check",
    "ChildWindow",
    "CodePanel",
    "Collapsible",
    "ColorDialog",
    "ColorPicker",
    "CompoundEntry",
    "Confirm",
    "ContextMenu",
    "CrudTable",
    "DangerButton",
    "DatePicker",
    "TimeField",
    "TimePicker",
    "Dialog",
    "DropField",
    "TagSelectField",
    "TreeSelectField",
    "Stepper",
    "DropZone",
    "Event",
    "common_families",
    "component_catalog",
    "families",
    "FieldLabel",
    "FlatButton",
    "FormEntry",
    "Frame",
    "HintLabel",
    "HotApp",
    "ICON_PATH",
    "IconButton",
    "ImageViewer",
    "LOGO_PATH",
    "Label",
    "LazyList",
    "LineChart",
    "LinkButton",
    "LoadingOverlay",
    "MenuBar",
    "MenuTarget",
    "Misc",
    "Notifier",
    "OutlineButton",
    "PageBase",
    "PageSwitcher",
    "PageHeader",
    "PageRebuilder",
    "Pagination",
    "PasswordEntry",
    "PathField",
    "PieChart",
    "Popover",
    "PrimaryButton",
    "ProgressBar",
    "Progress",
    "Prompt",
    "RadarChart",
    "RangeSlider",
    "RingProgress",
    "Row",
    "ScatterChart",
    "Scrollable",
    "SearchBox",
    "font_scale",
    "set_font_family",
    "set_font_scale",
    "SYSTEM_SOUNDS",
    "play_system_sound",
    "sound_names",
    "SecondaryButton",
    "SeekBar",
    "SectionTitle",
    "Segmented",
    "SHAPES",
    "Shape",
    "SideGroup",
    "SideGroupBar",
    "SidebarNav",
    "Skeleton",
    "Slider",
    "Spinner",
    "Splitter",
    "SplitButton",
    "StatusBar",
    "SoftButton",
    "Steps",
    "StringVar",
    "Switch",
    "Table",
    "Tabs",
    "Tag",
    "TreeRow",
    "TreeTable",
    "TextArea",
    "Timeline",
    "ToolbarEntry",
    "Tooltip",
    "TreeView",
    "Wizard",
    "__version__",
    "apply_appearance",
    "apply_appearance_fast",
    "apply_backdrop",
    "attach_edit_menu",
    "attach_menu",
    "bind_config",
    "bind_focus_border",
    "color_of",
    "current_backdrop",
    "divider",
    "vertical_divider",
    "empty_hint",
    "get_appearance_mode",
    "has_dnd",
    "icon",
    "icon_names",
    "icon_path",
    "is_dark",
    "load_logo",
    "notify",
    "pick_path",
    "radio_group",
    "Radio",
    "RadioGroup",
    "register_icon",
    "recolor_tree",
    "repaint_native",
    "set_appearance_mode",
    "set_caption_buttons",
    "set_default_color_theme",
    "set_titlebar_dark",
    "set_window_brush",
    "set_window_icon",
    "style_scrollable",
    "style_scrollbar",
    "sugar",
    "unregister_icon",
    "theme",
    "theming",
    "unbind_config",
    "tokens",
]


def __getattr__(name: str) -> Any:
    """按需导入 ``ImageViewer``；未装 Pillow 不影响其余控件。"""
    if name == "ImageViewer":
        from .image_view import ImageViewer

        return ImageViewer
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
