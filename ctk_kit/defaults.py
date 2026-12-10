"""全局可覆盖的默认值。

按组件分组的字典（:data:`BUTTON_PRIMARY` 等）在应用启动时改一次，之后新建的组件即生效；
字典初值等于工厂方法原本的硬编码值，``pop`` 掉某项即回到 ctk-kit 内建默认值。
"""

from __future__ import annotations

from typing import Any, Dict

from . import tokens as T

# ---- 哨兵：区分「没传参数」与「显式传了 None」 ----

_UNSET = object()


# ---- 按钮 ----

#: 直接 ``CTkButton(...)`` 的基础默认值；Primary/Secondary 工厂各用独立分组。
BUTTON_BASE: Dict[str, Any] = {
    "font": T.FONT_BODY,
    "height": 38,
    "corner_radius": T.RADIUS_SMALL + 1,
    "fg_color": T.COLOR_SOFT,
    "hover_color": T.COLOR_SOFT_HOVER,
    "text_color": T.COLOR_TEXT,
    "border_spacing": 10,
}

#: 主按钮（PrimaryButton）默认值。
BUTTON_PRIMARY: Dict[str, Any] = {
    "width": 120,
    "height": 38,
    "corner_radius": T.RADIUS_SMALL + 1,
    "font": T.FONT_BODY,
}

#: 次要按钮（SecondaryButton）默认值。
BUTTON_SECONDARY: Dict[str, Any] = {
    "width": 76,
    "height": 34,
    "font": T.FONT_SMALL,
}

#: 危险按钮（DangerButton）默认值。
BUTTON_DANGER: Dict[str, Any] = {
    "width": 76,
    "height": 34,
    "corner_radius": T.RADIUS_SMALL,
    "font": T.FONT_SMALL,
}

#: 描边按钮（OutlineButton）默认值。
BUTTON_OUTLINE: Dict[str, Any] = {
    "width": 76,
    "height": 34,
    "font": T.FONT_SMALL,
    "corner_radius": T.RADIUS_SMALL,
}

#: 扁平按钮（FlatButton）默认值；微型字号 + 极小内边距，高度约为 SecondaryButton 的一半。
BUTTON_FLAT: Dict[str, Any] = {
    "font": T.FONT_MICRO,
    "corner_radius": T.RADIUS_SMALL,
    "border_spacing": 1,
}

#: 软按钮（SoftButton）默认值；比 FlatButton 再小一号（字号相同、内边距更紧）。
BUTTON_SOFT: Dict[str, Any] = {**BUTTON_FLAT, "font": T.FONT_MICRO2}


# ---- 输入 ----

#: 单行输入框（CTkEntry）默认值。
ENTRY: Dict[str, Any] = {
    "height": 38,
    "border_width": 1,
    "corner_radius": T.RADIUS_SMALL,
}


# ---- 工具函数 ----

def _resolve_defaults(group: Dict[str, Any], kwargs: Dict[str, Any]) -> None:
    """把 ``group`` 的默认值 ``setdefault`` 进 ``kwargs``。

    已显式传入的键保持不变，未传的按 ``group`` 补上。
    """
    for key, value in group.items():
        kwargs.setdefault(key, value)


def _resolve_group(group: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    """工厂函数用：先铺 ``group`` 默认值，再用 ``values`` 中显式传入的值覆盖。

    ``values`` 里值为 :data:`_UNSET` 的键视为未传，返回新 dict 可直接透传给构造函数。
    """
    resolved: Dict[str, Any] = {}
    for key, value in group.items():
        resolved[key] = value
    for key, value in values.items():
        if value is not _UNSET:
            resolved[key] = value
    return resolved
