# 文件

![文件](../assets/guide-files.png){ loading=lazy }

## 作用

选路径和收拖放：一个「输入框 + 浏览按钮」，一个「把文件拖进来」。

> 取值型控件统一用 `get()` 读、`set(...)` 写。

## PathField

### 作用

路径输入框，右侧内嵌文件 / 文件夹图标，点图标等同于点「浏览」；默认还接受拖放，把文件拖进输入框就填好路径。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `mode` | `str` | `"file"` | `"file"` 选文件 / `"folder"` 选文件夹 |
| `placeholder` | `str` | `""` | 占位文字 |
| `width` | `int` | `None` | 固定整块宽度（含右侧图标）；不传由内容撑开 |
| `filetypes` | `list` | `None` | `mode="file"` 时的类型过滤，格式同 `askopenfilename` |
| `accept_drop` | `bool` | `True` | 是否接受拖放 |
| `on_change` | `Callable[[str], None]` | `None` | 内容变化回调（输入、`set()` 都会触发） |
| `on_pick` | `Callable[[str], None]` | `None` | 选定路径回调：只在浏览或拖放后触发，适合「选完自动读取」 |
| `readonly` | `bool` | `False` | 只读时不能改、也不能点浏览 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `get()` / `set(path)` | 读 / 写路径（`set()` 会触发 `on_change`，不触发 `on_pick`） |
| `clear()` | 清空 |
| `browse()` | 弹选择框，返回选中的路径，取消返回 `""` |
| `set_readonly(flag)` | 只读开关 |
| `bind_config(target)` | 绑定 conf_base 的 `str` 配置项；键入、浏览、拖放选定后都会立即写回 |
| `unbind_config()` | 解除 `bind_config` 建立的绑定 |

### 示例

```python
path = PathField(card.body, mode="folder", placeholder="选择一个目录",
                 on_change=lambda p: print("现在指向", p))
path.pack(fill="x", padx=16, pady=(0, 12))

print(path.get())
```

## DropZone

### 作用

一块虚线框区域，把文件或文件夹拖进去，松手后回调完整路径。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `on_path` | `Callable[[str], None]` | 必填 | 拖入后的回调，参数是路径 |
| `mode` | `str` | `"any"` | `"any"` / `"file"` / `"folder"` |
| `height` | `int` | `96` | 高度 |
| `text` | `str` | `"把文件或文件夹拖到这里"` | 主文字 |
| `hint` | `str` | `""` | 下面一行灰色提示 |

### 示例

```python
zone = DropZone(card.body, on_path=lambda p: print("收到", p), mode="file")
zone.pack(fill="x", padx=16, pady=(0, 12))
```

## pick_path

### 作用

直接弹系统的文件 / 文件夹选择框，不建控件。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父窗口 |
| `mode` | `str` | `"file"` | `"file"` / `"folder"` |
| `title` | `str` | `None` | 对话框标题 |
| `initialdir` | `str` | `None` | 起始目录 |
| `filetypes` | `Sequence[(说明, 通配符)]` | `None` | 文件类型过滤 |

### 示例

```python
path = pick_path(app, mode="file", title="选择配置",
                 filetypes=[("JSON", "*.json")])
if path:
    load(path)
```
