"""全局可覆盖的默认值。

ctk-kit 里每个按钮 / 输入框 / 滑块都有一组内建默认值，散在构造函数里。
这让改全局非常痛苦——你想把所有主按钮加高 4px，就得把整个项目里每一处
``PrimaryButton(..., height=...)`` 都翻出来改。

这里提供一组按组件分组的字典，统一放在 :data:`BUTTON_PRIMARY` 等里。
应用启动时改一次，后续新建的组件就都用你改过的值。不改也没事——这些字典
里的初值就是 ctk-kit 的工厂方法原本的硬编码值，只是换了一个集中位置。

用法::

    import ctk_kit as ctk

    # 把所有主按钮加高 4px、圆角加大
    ctk.defaults.BUTTON_PRIMARY["height"] = 42
    ctk.defaults.BUTTON_PRIMARY["corner_radius"] = 12

    # 次要按钮默认宽度加长
    ctk.defaults.BUTTON_SECONDARY["width"] = 96

    # 新建的按钮自动使用新值，已存在的不受影响
    save = ctk.PrimaryButton(card.row(1), "保存")
    cancel = ctk.SecondaryButton(card.row(1), "取消")

    # 也可以把颜色一起换掉
    ctk.defaults.BUTTON_PRIMARY["fg_color"] = "#3b82f6"
    ctk.defaults.BUTTON_PRIMARY["text_color"] = "#ffffff"

想改多少、改哪些组件、什么时候调，全在你手里。

## 组件组

| 字典 | 覆盖对象 | 可调的键 |
| --- | --- | --- |
| ``BUTTON_PRIMARY`` | PrimaryButton | width / height / corner_radius / font |
| ``BUTTON_SECONDARY`` | SecondaryButton | width / height / font |
| ``BUTTON_DANGER`` | DangerButton | width / height / corner_radius / font |
| ``BUTTON_OUTLINE`` | OutlineButton | width / height / font / corner_radius |
| ``BUTTON_BASE`` | 直接 ``CTkButton(...)`` | height / corner_radius / font / fg_color / text_color ... |
| ``ENTRY`` | CTkEntry | height / border_width / corner_radius |

只覆盖各自组件**已经内建了默认值**的那几项；没在字典里的键（比如图标、
``border_width``）不会被 defaults 覆盖。

## 恢复

把字典里某一项 ``pop`` 掉（或程序重开）就回到 ctk-kit 的内建默认值。
``BUTTON_BASE`` 和 ``BUTTON_FLAT`` 这种被其它字典引用的，改了会连锁影响
——``BUTTON_SOFT`` 用 ``{**BUTTON_FLAT}`` 来初始化，所以 FLAT 变了 SOFT 也跟着变。
"""

from __future__ import annotations

from typing import Any, Dict

from . import tokens as T

# ---------------------------------------------------------------------------
# 哨兵：用来区分「用户没传这个参数」和「用户传了一个 None」
# ---------------------------------------------------------------------------

_UNSET = object()


# ---------------------------------------------------------------------------
# 按钮
# ---------------------------------------------------------------------------

#: 直接 ``CTkButton(...)`` 的基础默认值。
#: ``PrimaryButton`` / ``SecondaryButton`` 等工厂函数不直接用它，
#: 它们用下面的 BUTTON_PRIMARY / BUTTON_SECONDARY 各自独立的组。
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
    "height": 30,
    "font": T.FONT_SMALL,
}

#: 危险按钮（DangerButton）默认值。
BUTTON_DANGER: Dict[str, Any] = {
    "width": 76,
    "height": 30,
    "corner_radius": T.RADIUS_SMALL,
    "font": T.FONT_SMALL,
}

#: 描边按钮（OutlineButton）默认值。
BUTTON_OUTLINE: Dict[str, Any] = {
    "width": 76,
    "height": 30,
    "font": T.FONT_SMALL,
    "corner_radius": T.RADIUS_SMALL,
}

#: 扁平按钮（FlatButton）默认值。
BUTTON_FLAT: Dict[str, Any] = {
    "font": T.FONT_SMALL,
    "corner_radius": T.RADIUS_SMALL,
    "border_spacing": 6,
}

#: 软按钮（SoftButton）默认值；SoftButton 继承 FlatButton，默认值用 FlatButton 那一套。
BUTTON_SOFT: Dict[str, Any] = {**BUTTON_FLAT}


# ---------------------------------------------------------------------------
# 输入
# ---------------------------------------------------------------------------

#: 单行输入框（CTkEntry）默认值。
ENTRY: Dict[str, Any] = {
    "height": 38,
    "border_width": 1,
    "corner_radius": T.RADIUS_SMALL,
}


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _resolve_defaults(group: Dict[str, Any], kwargs: Dict[str, Any]) -> None:
    """把 ``group`` 里的默认值 ``setdefault`` 到 ``kwargs``。

    ``group`` 是一组默认值（比如 :data:`BUTTON_PRIMARY`），``kwargs`` 是
    调用者传进来的关键字参数。已经显式传过的保持不变，没传的按 group 补上。
    """
    for key, value in group.items():
        kwargs.setdefault(key, value)


def _resolve_group(group: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    """工厂函数用的解析器：

    先让 ``group``（如 :data:`BUTTON_PRIMARY`）把所有可覆盖的键填上，再用
    ``values`` 里用户**显式传过**的值覆盖回去。``values`` 中用 :data:`_UNSET`
    占位的键视为「没传」，不会覆盖 defaults。

    返回一个新 dict，调用时直接透传给构造函数就行::

        def PrimaryButton(master, text, *, width=_UNSET, height=_UNSET, ...):
            kwargs = _resolve_group(BUTTON_PRIMARY, {
                "width": width, "height": height, "font": font, "corner_radius": radius,
            })
            return CTkButton(master, text=text, **kwargs,
                             fg_color=T.COLOR_ACCENT, ...)
    """
    resolved: Dict[str, Any] = {}
    for key, value in group.items():
        resolved[key] = value
    for key, value in values.items():
        if value is not _UNSET:
            resolved[key] = value
    return resolved
