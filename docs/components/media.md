# 媒体与颜色

![媒体与颜色](../assets/guide-media.png){ loading=lazy }

## 作用

图片、头像和取色：都是「围绕一张图或一个颜色」的控件。

> 取值型控件统一用 `get()` 读、`set(...)` 写。

## Avatar

### 作用

圆形头像：可以显示图片，也可以只显示首字母；右下角可以带状态点。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `text` | `str` | `""` | 没有图片时显示的文字（一般给首字母） |
| `image` | `str` / `PIL.Image` | `None` | 图片路径或图片对象 |
| `size` | `int` | `40` | 直径 |
| `status` | `str` | `None` | 右下角状态点：`"online"` / `"busy"` / `"away"` |

### 方法

| 方法 | 说明 |
| --- | --- |
| `set_text(text)` | 改文字 |
| `set_image(image)` | 换图片 |
| `set_status(status)` | 改状态点 |

### 示例

```python
row = card.row(1)
avatar = Avatar(row, text="加", size=36, status="online")
avatar.pack(side="left")
```

## ImageViewer

### 作用

带缩放和适配模式的图片查看器。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `height` | `int` | `320` | 高度 |
| `min_zoom` / `max_zoom` | `float` | `1.0` / `8.0` | 缩放范围 |
| `empty_text` | `str` | `"还没有图片"` | 空状态文字 |
| `on_zoom` | `Callable[[float], None]` | `None` | 缩放回调 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `set_image(source)` | 换图片（路径或 `PIL.Image`） |
| `fit(mode)` | 改适配模式：`contain` / `cover` / `fill` |
| `set_zoom(scale)` / `zoom(delta)` | 设置 / 增减缩放 |

### 示例

```python
viewer = ImageViewer(card.body, height=220)
viewer.pack(fill="both", expand=True, padx=16, pady=(0, 12))
viewer.set_image("你的图片.png")   # 换成实际路径
viewer.zoom(0.2)
```

## ColorPicker

### 作用

一个色块（或一行色块），点开弹出取色面板；也可以只读展示当前颜色。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `value` | `str` | `"#2563eb"` | 初始颜色 |
| `colors` | `Sequence[str]` | `None` | 可选色板；不传用内置色板 |
| `command` | `Callable[[str], None]` | `None` | 选色回调 |
| `width` | `int` | `130` | 宽度 |
| `readonly` | `bool` | `False` | 只读时点不开 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `get()` / `set(color)` | 读 / 写当前颜色（等价于 `get()` / `set()`） |
| `open()` / `close()` | 开 / 关取色面板 |
| `set_readonly(flag)` | 只读开关 |

### 示例

```python
picker = ColorPicker(card.body, value="#4f46e5",
                     colors=["#4f46e5", "#10b981", "#ef4444"])
picker.pack(anchor="w", padx=16, pady=(0, 12))
print(picker.get())
```

## ColorDialog

### 作用

独立的取色对话框，`show()` 阻塞返回选中的颜色，取消返回 `None`。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父窗口 |
| `value` | `str` | `"#4f46e5"` | 初始颜色 |
| `title` | `str` | `"选择颜色"` | 标题 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `show()` | 弹出并返回颜色字符串或 `None` |

### 示例

```python
picker = ColorPicker(card.body, value="#4f46e5")
color = ColorDialog(app, value=picker.get()).show()
if color:
    picker.set(color)
```

## 系统音效

### 作用

调用 Windows 自带的系统提示音，不打包音频文件；平台没有系统音效时退回 Tk 的 `bell()`。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | `"SystemDefault"` | 系统音效别名，见 `sound_names()` |
| `root` | `tk.Misc` | `None` | 非 Windows 环境下用来响铃的窗口；不传用默认根窗口 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `play_system_sound(name, root=None)` | 播放一次指定音效 |
| `sound_names()` | 返回全部可用的音效别名 |
| `SYSTEM_SOUNDS` | 「中文名 → 别名」的字典，可直接用来铺按钮 |

### 示例

```python
from ctk_kit import SYSTEM_SOUNDS, play_system_sound, sound_names

play_system_sound("SystemAsterisk")
for label, name in SYSTEM_SOUNDS.items():
    print(label, name)
```
