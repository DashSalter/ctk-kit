# 按钮

![按钮](../assets/guide-buttons.png){ loading=lazy }

## 作用

一句话：点了会执行一件事的方块。主按钮用于「保存 / 确定」，次按钮用于「取消」，
危险按钮用于删除这类不可逆操作。

## PrimaryButton

### 作用

主操作按钮：实心主色底、白色文字，一屏里通常只放一个。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `text` | `str` | `""` | 按钮文字 |
| `command` | `Callable[[], None]` | `None` | 点击回调 |
| `width` | `int` | `120` | 宽度（逻辑像素） |
| `height` | `int` | `38` | 高度 |
| `icon` | `str` | `""` | 图标名（如 `"download"`），不传就不显示 |
| `icon_size` | `int` | `15` | 图标边长 |
| `icon_side` | `str` | `"left"` | 图标在文字左侧还是右侧 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `set_text(text)` | 改文字 |
| `get_text()` | 读文字 |
| `set_icon(name, size=15, side="left")` | 换图标 / 去掉图标（`name=""`） |
| `set_icon_side(side)` | 只改图标位置 |
| `disable()` / `enable()` | 禁用 / 启用；禁用后变灰且点不动 |
| `set_fg_color(color)` | 改底色，`"transparent"` 表示透明 |
| `on_click(fn)` | 再挂一个点击回调（可以挂多个） |

### 示例

```python
row = card.row(1)
save = PrimaryButton(row, "保存", command=lambda: print("保存"), width=96)
save.pack(side="left")

save.set_text("已保存").disable()
```

## 变体

这四个和 `PrimaryButton` 的参数、方法完全一样，只换配色，按场景挑一个即可：

| 组件 | 外观 | 用在哪 |
| --- | --- | --- |
| `SecondaryButton` | 浅底；`border_width=1` 时多一圈细边 | 取消、次要操作 |
| `DangerButton` | 淡红底、红字 | 删除、清空 |
| `OutlineButton` | 空心底、1px 彩色描边 | 需要边界但不想抢视线的操作 |
| `FlatButton` | 无底色，只有文字 | 工具栏、行内链接 |
| `SoftButton` | 浅色底、深色字 | 一排并列的次级操作 |

```python
row = card.row(1)
SecondaryButton(row, "取消", command=lambda: print("取消")).pack(side="left")
DangerButton(row, "删除", command=lambda: print("删除")).pack(side="left", padx=(8, 0))
OutlineButton(row, "稍后处理", tone="accent").pack(side="left", padx=(8, 0))
FlatButton(row, "了解更多", command=lambda: print("文档")).pack(side="left", padx=(8, 0))
SoftButton(row, "复制", command=lambda: print("复制")).pack(side="left", padx=(8, 0))
```

## OutlineButton

### 作用

描边按钮：空心底 + 1px 描边，文字默认用正文色；悬停只铺一层淡底，不会变成实心块。
描边颜色由 `tone` 决定，文字颜色可以用 `text_color` 单独改；`toggle=True`
时变成开关式按钮，点一下保持高亮、再点一下取消。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `text` | `str` | 必填 | 按钮文字 |
| `command` | `Callable[[], None]` | `None` | 点击回调；toggle 时在切换之后调用 |
| `tone` | `str` | `"accent"` | `accent` 主色 / `neutral` 灰色 / `danger` 红色 |
| `text_color` | `ColorToken` | `None` | 文字颜色，默认跟随正文色 `COLOR_TEXT` |
| `toggle` | `bool` | `False` | 点击保持高亮，再点取消 |
| `width` | `int` | `76` | 宽度（逻辑像素） |
| `height` | `int` | `30` | 高度 |
| `font` | `FontSpec` | `FONT_SMALL` | 字体规格 |
| `radius` | `int` | `8` | 圆角半径 |

### 示例

```python
row = card.row(1)
pin = OutlineButton(row, "固定", toggle=True)                      # 点一下保持高亮
OutlineButton(row, "稍后处理").pack(side="left")                    # 主色描边
OutlineButton(row, "忽略", tone="neutral").pack(side="left", padx=(8, 0))     # 灰色描边
OutlineButton(row, "删除", tone="danger").pack(side="left", padx=(8, 0))      # 红色描边
OutlineButton(row, "仅描边", text_color=COLOR_DANGER).pack(side="left", padx=(8, 0))  # 只改文字色
pin.pack(side="left", padx=(8, 0))
pin.get_toggled()          # True / False
pin.set_toggled(False)     # 程序里取消高亮
```

`tone` 传其他值会抛 `ValueError`。

## 带图标的按钮

主按钮、次要按钮、危险按钮、描边按钮都可以直接传 `icon` 与 `icon_side`，
不需要再写 `configure`：

```python
download = PrimaryButton(row, "下载", width=110, icon="download", icon_side="left")
share = SecondaryButton(row, "分享", width=96, icon="share", icon_side="right")
```

运行中换图标或换位置用方法，写法和 `set_text` 一致：

```python
download.set_icon("copy", size=15, side="right")   # 换图标并放到右边
download.set_icon_side("left")                     # 只换位置
download.set_icon("")                              # 去掉图标
```

## LinkButton

### 作用

文字链接：没有底色和描边，只有一行文字；默认与正文同色，不抢视线，
悬停时铺一层很浅的背景，适合「忘记密码？」「查看详情」这类动作。

要强调或警示时再给 `tone`，它才换成主色 / 灰 / 红。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `text` | `str` | 必填 | 链接文字 |
| `command` | `Callable[[], None]` | `None` | 点击回调 |
| `tone` | `Optional[str]` | `None` | 默认正文文字色；`accent` 主色 / `neutral` 灰色 / `danger` 红色 |
| `hover` | `bool` | `True` | 悬停时是否出现浅背景；`False` 时完全不变色 |
| `font` | `FontSpec` | `FONT_SMALL` | 字体规格 |

### 示例

```python
row = card.row(1)
LinkButton(row, "查看详情").pack(side="left")
LinkButton(row, "主色链接", tone="accent").pack(side="left", padx=(16, 0))
LinkButton(row, "忘记密码？", tone="neutral").pack(side="left", padx=(16, 0))
LinkButton(row, "删除账号", tone="danger").pack(side="left", padx=(16, 0))
```

## IconButton

### 作用

纯图标按钮：正方形、无底色，只显示一个图标；`tone="danger"` 时悬停铺淡红底。
图标名见 `icons`（如 `heart`、`copy`、`setting`、`delete`）。

### 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `master` | `tk.Misc` | 必填 | 父容器 |
| `name` | `str` | 必填 | 图标名 |
| `command` | `Callable[[], None]` | `None` | 点击回调 |
| `size` | `int` | `32` | 背景（悬停高亮区域）边长，和图标大小互不影响 |
| `icon_size` | `int` | `16` | 图标边长 |
| `tone` | `str` | `"neutral"` | `neutral` / `danger`，只影响悬停底色 |

`size` 控制背景，`icon_size` 控制图标；`size` 小于 `icon_size` 时图标会被裁掉，所以至少留 4px 余量。

### 方法

| 方法 | 说明 |
| --- | --- |
| `set_icon(name, size=None)` | 换图标；`size` 省略时沿用上一次的图标边长 |
| `set_command(command)` | 换点击回调 |

### 示例

```python
row = card.row(1)
IconButton(row, "heart").pack(side="left")
IconButton(row, "copy", size=24, icon_size=16).pack(side="left", padx=(8, 0))
IconButton(row, "delete", tone="danger").pack(side="left", padx=(8, 0))
```

收藏 / 取消收藏这种「同一个按钮换图标」，直接调 `set_icon`：

```python
fav = IconButton(row, "heart", size=32, icon_size=18)
fav.pack(side="left", padx=(8, 0))
state = {"on": False}


def toggle() -> None:
    state["on"] = not state["on"]
    fav.set_icon("heart2" if state["on"] else "heart", size=18)


fav.set_command(toggle)
```
