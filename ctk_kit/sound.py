# -*- coding: utf-8 -*-
"""系统音效：直接播放 Windows 自带的那套提示音。

不用音频文件、不用第三方库：Windows 上走 ``winsound`` 的 ``SND_ALIAS``，
播放的是控制面板「声音」里注册的提示音；其他平台退回到 Tk 的 ``bell()``。

运行::

    from ctk_kit import play_system_sound, sound_names
    play_system_sound("SystemAsterisk")   # 星号
    sound_names()                          # 全部可试的别名
"""

from __future__ import annotations

import sys

#: 系统音效：别名 → 中文说明。别名取自 Windows 注册表的 ``AppEvents``。
SYSTEM_SOUNDS: dict[str, str] = {
    "SystemAsterisk": "星号",
    "SystemExclamation": "感叹",
    "SystemQuestion": "疑问",
    "SystemHand": "错误",
    "SystemStart": "启动",
    "SystemExit": "退出",
    "SystemDefault": "默认",
    "SystemNotification": "通知",
    "SystemMenuCommand": "菜单命令",
    "SystemMenuPopup": "菜单弹出",
    "SystemRestore": "还原",
    "SystemRestoreDown": "还原（下）",
    "SystemRestoreUp": "还原（上）",
    "SystemMaximize": "最大化",
    "SystemMinimize": "最小化",
    "SystemEmptyRecycleBin": "清空回收站",
}


def sound_names() -> list:
    """全部可试的系统音效别名（顺序同 :data:`SYSTEM_SOUNDS`）。"""
    return list(SYSTEM_SOUNDS)


def play_system_sound(name: str = "SystemDefault", *, root=None) -> None:
    """播放一个系统音效。

    参数:
        name: 系统音效别名，见 :data:`SYSTEM_SOUNDS`。Windows 上别名没注册
            时通常静默播放默认声音，不会报错。
        root: 非 Windows 平台上用来 ``bell()`` 的 Tk 根窗口；不传就用当前
            默认根窗口。
    """
    if sys.platform == "win32":
        try:
            import winsound

            winsound.PlaySound(name, winsound.SND_ALIAS | winsound.SND_ASYNC)
            return
        except Exception:  # noqa: BLE001 - 播放失败就退回铃铛
            pass
    import tkinter as tk

    try:
        window = root or getattr(tk, "_default_root", None)
        if window is not None:
            window.bell()
    except Exception:  # noqa: BLE001 - 没有可用的 Tk 窗口
        return
