"""实时系统信息：CPU、内存、显存、磁盘和系统版本。

数据全部来自 Windows 自带接口：``ctypes`` 取 CPU/内存，``shutil`` 取磁盘，
显存优先读 ``nvidia-smi``，没有就用 PowerShell 读显卡信息兜底。
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import platform
import shutil
import socket
import string
import subprocess
import threading
import time
import winreg
from pathlib import Path

import ctk_kit as ctk

#: 刷新间隔（毫秒）。
_REFRESH_MS = 1000
_GB = 1024 ** 3


# ---- 系统数据 ----------------------------------------------------------

class _FileTime(ctypes.Structure):
    _fields_ = [
        ("low", wt.DWORD),
        ("high", wt.DWORD),
    ]


def _filetime_value(value: _FileTime) -> int:
    return (value.high << 32) | value.low


def cpu_times() -> tuple[int, int, int]:
    """取 CPU 的空闲 / 内核 / 用户累计时间（100ns 单位）。"""
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    ctypes.windll.kernel32.GetSystemTimes(
        ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
    )
    return _filetime_value(idle), _filetime_value(kernel), _filetime_value(user)


def cpu_usage(before: tuple[int, int, int], after: tuple[int, int, int]) -> float:
    """两次采样的差值算出 0~1 的使用率。"""
    idle = after[0] - before[0]
    total = (after[1] - before[1]) + (after[2] - before[2])
    return 0.0 if total <= 0 else max(0.0, min(1.0, 1.0 - idle / total))


def cpu_name() -> tuple[str, float]:
    """CPU 型号与基准频率（GHz），读注册表，失败时退回平台信息。"""
    key_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            name = str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
            mhz = float(winreg.QueryValueEx(key, "~MHz")[0])
            return name, mhz / 1000.0
    except OSError:
        return platform.processor() or "未知处理器", 0.0


class _MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", wt.DWORD),
        ("load", wt.DWORD),
        ("total_phys", ctypes.c_ulonglong),
        ("avail_phys", ctypes.c_ulonglong),
        ("total_page", ctypes.c_ulonglong),
        ("avail_page", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong),
        ("avail_virtual", ctypes.c_ulonglong),
        ("avail_extended", ctypes.c_ulonglong),
    ]


def memory_usage() -> tuple[int, int]:
    """返回 (已用, 总量) 字节。"""
    status = _MemoryStatus()
    status.length = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.total_phys - status.avail_phys, status.total_phys


def volumes() -> list[tuple[str, int, int]]:
    """枚举存在的盘符，返回 [(盘符, 已用, 总量)]。"""
    rows: list[tuple[str, int, int]] = []
    for letter in string.ascii_uppercase:
        root = Path(f"{letter}:\\")
        try:
            if not root.exists():
                continue
            usage = shutil.disk_usage(root)
        except OSError:
            continue
        rows.append((f"{letter}:", usage.used, usage.total))
    return rows


def uptime() -> str:
    """开机时长，格式 ``3 天 04:12``。"""
    seconds = ctypes.windll.kernel32.GetTickCount64() / 1000.0
    days, rest = divmod(int(seconds), 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    return f"{days} 天 {hours:02d}:{minutes:02d}" if days else f"{hours:02d}:{minutes:02d}"


def windows_version() -> str:
    """系统名称 + 版本号。"""
    path = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            product = str(winreg.QueryValueEx(key, "ProductName")[0])
            build = str(winreg.QueryValueEx(key, "CurrentBuild")[0])
            display = str(winreg.QueryValueEx(key, "DisplayVersion")[0])
    except OSError:
        return platform.platform()
    # Win11 的 ProductName 仍写着 Windows 10，用 build 号纠正
    if product.startswith("Windows 10") and int(build) >= 22000:
        product = product.replace("Windows 10", "Windows 11", 1)
    return f"{product} {display} (Build {build})"


def _run(command: list[str], timeout: float = 4.0) -> str:
    """静默执行命令，失败返回空串。"""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def query_nvidia() -> list[dict[str, object]]:
    """优先用 ``nvidia-smi`` 取名称和显存占用。"""
    text = _run([
        "nvidia-smi",
        "--query-gpu=name,memory.used,memory.total",
        "--format=csv,noheader,nounits",
    ])
    rows: list[dict[str, object]] = []
    for line in text.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 3:
            continue
        try:
            used = int(parts[1]) * 1024 * 1024
            total = int(parts[2]) * 1024 * 1024
        except ValueError:
            continue
        rows.append({"name": parts[0], "used": used, "total": total})
    return rows


def query_video_controllers() -> list[dict[str, object]]:
    """没有 nvidia-smi 时读 WMI：只有名称和总量，拿不到实时占用。"""
    text = _run([
        "powershell",
        "-NoProfile",
        "-Command",
        "Get-CimInstance Win32_VideoController | "
        "ForEach-Object { $_.Name + '|' + $_.AdapterRAM }",
    ])
    rows: list[dict[str, object]] = []
    for line in text.splitlines():
        name, _, ram = line.partition("|")
        try:
            total = int(ram.strip()) if ram.strip() else 0
        except ValueError:
            total = 0
        rows.append({"name": name.strip(), "used": None, "total": max(0, total)})
    return rows


def gpu_info() -> tuple[list[dict[str, object]], bool]:
    """返回 (显卡列表, 是否支持实时显存)。"""
    rows = query_nvidia()
    if rows:
        return rows, True
    return query_video_controllers(), False


def size_text(value: int) -> str:
    """字节转 GB/MB。"""
    if value >= _GB:
        return f"{value / _GB:.1f} GB"
    return f"{value / (1024 ** 2):.0f} MB"


def percent_text(ratio: float) -> str:
    return f"{ratio * 100:.0f}%"


# ---- 界面 --------------------------------------------------------------

app = ctk.App(title="系统信息", size=(820, 800))
area = ctk.Scrollable(app)
area.pack(fill="both", expand=True, padx=16, pady=16)


def card() -> ctk.Card:
    box = ctk.Card(area)
    box.pack(fill="x", pady=(0, 12))
    return box


def line(box: ctk.Card, index: int, *, pady: tuple[int, int]) -> ctk.Frame:
    """卡片里的一行；Card 内部统一用 grid 行，避免 pack/grid 混用。"""
    return box.row(index, fill="x", padx=16, pady=pady)


def header_row(
    box: ctk.Card, index: int, title: str, value: str = "", *, top: int = 14
) -> tuple[ctk.Label, ctk.Label]:
    """指标行的标题行：左边名称，右边数值。"""
    row = line(box, index, pady=(top, 0))
    name = ctk.Label(row, title, anchor="w")
    name.pack(side="left")
    text = ctk.Label(row, value, anchor="e", text_color=ctk.tokens.COLOR_MUTED)
    text.pack(side="right")
    return name, text


def bar_row(box: ctk.Card, index: int, **kwargs: object) -> ctk.Progress:
    """指标行的全宽进度条。"""
    row = line(box, index, pady=(8, 14))
    kwargs.setdefault("value", 0)
    bar = ctk.Progress(row, hint=True, **kwargs)
    bar.pack(fill="x", expand=True)
    return bar


# 处理器
cpu_box = card()
_, cpu_value = header_row(cpu_box, 1, "处理器", "0%")
cpu_title, ghz = cpu_name()
clock = f" · {ghz:.2f} GHz" if ghz else ""
ctk.Label(
    line(cpu_box, 2, pady=(4, 0)),
    f"{cpu_title} · {os.cpu_count()} 个逻辑处理器{clock}",
    anchor="w",
    text_color=ctk.tokens.COLOR_MUTED,
).pack(fill="x")
cpu_bar = bar_row(cpu_box, 3)

# 内存
mem_box = card()
_, mem_value = header_row(mem_box, 1, "系统内存", "读取中…")
mem_bar = bar_row(mem_box, 2)

# 显卡：先查一次确定名称和是否支持实时显存；每块显卡在卡内占一组行
gpu_rows, gpu_live = gpu_info()
gpu_box = card()
gpu_widgets: list[tuple[ctk.Label, ctk.Progress]] = []
row_index = 0
if not gpu_rows:
    row_index += 1
    ctk.Label(
        line(gpu_box, row_index, pady=(14, 14)),
        "未检测到显卡信息",
        anchor="w",
        text_color=ctk.tokens.COLOR_MUTED,
    ).pack(fill="x")
for gpu in gpu_rows:
    row_index += 1
    _, use_label = header_row(
        gpu_box, row_index, "显存", "占用读取中…", top=14 if row_index == 1 else 0
    )
    row_index += 1
    ctk.Label(
        line(gpu_box, row_index, pady=(4, 0)),
        str(gpu["name"]),
        anchor="w",
        text_color=ctk.tokens.COLOR_MUTED,
    ).pack(fill="x")
    row_index += 1
    use_bar = bar_row(gpu_box, row_index)
    gpu_widgets.append((use_label, use_bar))
if gpu_rows:
    row_index += 1
    ctk.HintLabel(
        line(gpu_box, row_index, pady=(0, 14)),
        "优先读 nvidia-smi；其它显卡只能显示型号和总量"
        if not gpu_live
        else "显存占用每 3 秒刷新一次",
    ).pack(anchor="w")

# 存储：所有磁盘放进同一张卡片
disk_box = card()
disk_widgets: list[tuple[ctk.Label, ctk.Progress]] = []
row_index = 0
for letter, used, total in volumes():
    row_index += 1
    text = f"{size_text(used)} / {size_text(total)}"
    _, label = header_row(
        disk_box, row_index, f"{letter} 盘", text, top=14 if row_index == 1 else 0
    )
    row_index += 1
    bar = bar_row(disk_box, row_index, value=used / total if total else 0)
    disk_widgets.append((label, bar))

# 系统
sys_box = card()
system_labels: dict[str, ctk.Label] = {}
system_lines = [
    ("设备名称", socket.gethostname()),
    ("操作系统", windows_version()),
    ("运行时长", uptime()),
    ("Python", platform.python_version()),
]
last_item = len(system_lines)
for item_index, (title, value) in enumerate(system_lines, start=1):
    item_row = line(
        sys_box,
        item_index,
        pady=(14, 14) if item_index == last_item else (14, 0) if item_index == 1 else (10, 0),
    )
    ctk.Label(item_row, title, anchor="w").pack(side="left")
    value_label = ctk.Label(
        item_row, value, anchor="e", text_color=ctk.tokens.COLOR_MUTED
    )
    value_label.pack(side="right")
    system_labels[title] = value_label


# ---- 实时刷新 ----------------------------------------------------------

#: nvidia-smi 的结果由后台线程写入，界面线程只读。
_gpu_cache: list[dict[str, object]] = list(gpu_rows)
_gpu_lock = threading.Lock()


def gpu_worker() -> None:
    """后台每 3 秒取一次显存占用，避免阻塞界面。"""
    while True:
        rows = query_nvidia()
        if rows:
            with _gpu_lock:
                _gpu_cache[:] = rows
        time.sleep(3)


if gpu_live:
    threading.Thread(target=gpu_worker, daemon=True).start()


def refresh_gpu() -> None:
    with _gpu_lock:
        rows = list(_gpu_cache)
    for (label, bar), gpu in zip(gpu_widgets, rows):
        used = gpu["used"]
        total = int(gpu["total"] or 0)
        if used is None or total <= 0:
            label.set_text("用量不可用")
            bar.set(0, animate=False)
            continue
        ratio = max(0.0, min(1.0, int(used) / total))
        label.set_text(f"{size_text(int(used))} / {size_text(total)}")
        bar.set(ratio, animate=False)


def refresh_memory() -> None:
    used, total = memory_usage()
    ratio = used / total if total else 0
    mem_value.set_text(f"{size_text(used)} / {size_text(total)}")
    mem_bar.set(ratio, animate=False)


def refresh_disks() -> None:
    for (label, bar), (letter, used, total) in zip(disk_widgets, volumes()):
        ratio = used / total if total else 0
        label.set_text(f"{size_text(used)} / {size_text(total)}")
        bar.set(ratio, animate=False)


state = {"times": cpu_times(), "counter": 0}


def tick() -> None:
    """每秒刷新 CPU 和显存，内存每 2 秒、磁盘每 5 秒。"""
    state["counter"] += 1
    now = cpu_times()
    usage = cpu_usage(state["times"], now)
    state["times"] = now
    cpu_value.set_text(percent_text(usage))
    cpu_bar.set(usage, animate=False)
    refresh_gpu()
    if state["counter"] % 2 == 0:
        refresh_memory()
    if state["counter"] % 5 == 0:
        refresh_disks()
    system_labels["运行时长"].set_text(uptime())
    app.after(_REFRESH_MS, tick)


refresh_memory()
refresh_disks()
refresh_gpu()
tick()


if __name__ == "__main__":
    app.mainloop()
