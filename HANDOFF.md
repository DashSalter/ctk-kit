# ctk-kit 交接（2026-11-30）

> **当前工作区是 0.19.0 的未提交状态**：库和示例都能跑，`git log` 最新提交还停在
> 0.17.0（`3494df1`）。先读第 2 节再动代码，别把未提交改动覆盖掉。

## 1. 一眼看懂

- 路径 `F:\ctk-ui-kit`，分支 `main`，版本 **0.19.0**（`pyproject.toml:7`、`ctk_kit/__init__.py:42`）。
- 环境：`.venv\Scripts\python.exe`（3.12.9）、CustomTkinter 6.0.0、Pillow、Cython 3.3.1、MSVC 2022。
- 远端 `origin` / `gitee` 都是 <https://gitee.com/kuangjianke/ctk-kit>。
- `ctk_kit/` 纯 Python，`len(__all__) == 157`。
- Windows 底层在 `_src/{win32,glass,frost_layer}.py`，用 `tools/build_core.py` 编成
  `ctk_kit/core/*.pyd`；`tools/`、`article/` 已移出版本库（本地保留）。
- 示例：`examples/basics/window.py`（19 个页面）、`examples/参考小示例/`、
  `examples/shop_demo/`、`examples/music_player/`、`examples/charts/`、`examples/easy_start/`、
  `examples/图标.py`、`examples/字体.py`。
- 文档：MkDocs + Material，`docs/components/` 15 份，`mkdocs.yml` nav 已登记，
  线上 <https://dashsalter.github.io/ctk-kit/>。

```powershell
.venv\Scripts\python.exe -m compileall -q ctk_kit examples
.venv\Scripts\python.exe -c "import ctk_kit"
.venv\Scripts\python.exe examples\basics\window.py     # 起演示
.venv\Scripts\python.exe -m mkdocs build --strict
```

## 2. 工作区现状（交接重点）

- `git status`：54 个已跟踪文件改动（+3031 / −2772），另有 7 项未跟踪。
- 未跟踪、**需要提交**：
  - `ctk_kit/icons.py`（内置图标 API）
  - `ctk_kit/side_group.py`（按钮组 SideGroup）
  - `examples/basics/code_block.py`（示例页「查看实现」弹窗，code_button / code_popup）
  - `examples/basics/progress_page.py`（滑动与进度条页）
  - `examples/shop_demo/`（商店示例）
  - `examples/字体.py`（字体页示例）
- 未跟踪、**应删除**：根目录 `ui_prefs.json`（demo 运行生成，`.gitignore` 里只忽略了
  `examples/参考小示例/ui_prefs.json`，建议加一条根路径 `ui_prefs.json`）。
- 0.19.0 的 CHANGELOG、pyproject、`__version__` 都已写好，**只差提交**。
- `examples/参考小示例/多级菜单.py` 已删除（内容迁到 `menu_page.py`）；`examples/basics/demo.py`
  已改名 `code_block.py`，16 个示例页的 import 已跟着改。

## 3. 0.18.0 → 0.19.0 的 API 变更

**新增**

- 图标：`icon(name, size, color=..., dark_color=...)`、`icon_names()`、`icon_path()`、
  `register_icon(name, path)`、`unregister_icon(name)`；内置 40 个单色 PNG（`ctk_kit/Icon/`，
  文件名即图标名），4 倍分辨率渲染后交给 `CTkImage`。
- `Label(..., icon=, icon_size=, icon_side=)`、`Label(copyable=True)` / `copy()`。
- `LinkButton`（无底色文字链接，`tone` 三档、`hover=False` 关悬停底色）。
- `IconButton` 是 **`CTkLabel` 子类**：`size` 是背景边长、`icon_size` 是图标边长，
  `set_icon(name, size=...)` / `set_command()` 可运行时切换。
- 按钮工厂 `PrimaryButton/SecondaryButton/DangerButton/OutlineButton` 支持 `icon` / `icon_size` /
  `icon_side`；`_ButtonBase` 提供 `set_icon` / `set_icon_side`。
- `SideGroup`（按钮组）：`orientation="vertical"/"horizontal"`、`width`、`item_height`、
  **`height`（整体高度，竖排均分给每一项，本轮加）**。
- `SeekBar`（可拖动进度条）；`Progress(hint=)` / `RangeSlider(hint=)` 悬停提示。
- `Alert` / `Confirm` / `Prompt`（PascalCase，旧小写保留为别名）。
- 对话框 / 下拉 / 选择等组件的三角箭头改用内置 `chevron-*` 图标。

**变更**

- `Valuable` 变成空标记类，`get_value()` / `set_value()` **已删除**；全库统一 `get()` / `set()`。
- `Spinner` / `Stepper` / `Slider` / `RangeSlider` 的 `from_` 改名 `start`。
- `SecondaryButton(border=True)` 改成 `border_width=1`。
- `OutlineButton` 增加 `toggle`、`text_color`。
- `DropField`：`values=` / `tags=` 可直接传（不用 lambda），`set_tag` / `set_tags` / `clear_tags`，
  整行高亮，`width`。
- `LazyList(on_load=...)` 回调已加载数 / 总数。
- `attach_menu` 的 items 支持子菜单简写 `(文字, [...])` 和 `"-"`。
- `Timeline` 紧凑化：行高 45–58 物理，竖线与圆点中心对齐、标题与圆点中线对齐。

**移除**

- `Row.add()`、`Form`、`Row.label()` 已删除；`FormEntry` 合并进 `CTkEntry`（`FormEntry` 保留为别名）。
- `Card.row()` 返回 `Row`；字段行用 `FieldLabel(row, "标签").pack(side="left")`，
  控件自己 `.pack(...)`。
- 页面/控件统一用 `pack` / `grid` / `place` 链式返回自身（`Chainable`）。

## 4. 示例与文档的现行约定

- 每张卡：`Card(area, inside_title="标题")`、`box.pack(fill="x", pady=15)`。
- 卡片右上角：`code_button(box, CODE).place(relx=1.0, x=-12, y=10, anchor="ne")`，
  悬停「查看实现」，弹窗里是可复制代码；**不要再写 `under_code(...)` / 卡内说明 HintLabel**，
  说明写进代码字符串首段注释（注释在上一行、示例之间空一行）。
- 页面结构：`XxxPageUI(PageBase)` 只建控件，`XxxPage` 在 `when_built` 里 `bind_events()`；
  状态回显用页面底部 `self.feedback = HintLabel(...)`。
- 按钮点击回显用 `notify(self.winfo_toplevel(), text)`，不要用页面内常驻回显条。
- 19 个页面：总览 / 按钮 / 组件 / 输入 / 下拉 / 选择切换 / 展开 / 时间日期 / 表格 / 图片 /
  提示 / 对话框 / 菜单 / 列表 / 滑动与进度条 / 杂项 / 主题 / 个人中心 / 设置。
  搜索框演示在「输入」页，菜单演示在「菜单」页。
- 文档结构：`## 作用` → 每组件 `## 名称` → `### 作用 / ### 参数 / ### 方法 / ### 示例`。

## 5. 坑（务必先看）

- **一个进程只能建一个 `ctk_kit.App()`**：第二个会报
  `TclError: image "pyimage2" doesn't exist` 或 `can't invoke "font" command: application has been destroyed`。
  每页冒烟必须独立进程。
- CTk 的 `place()` 不接受 `width` / `height`（抛 `ValueError`）；原生 `tk.Frame` 的 `place` 用物理像素，
  和 CTk 控件的逻辑坐标（×1.25）混用时必须手动换算（Timeline 的竖线就是这么修的）。
- `hover_color` 不接受 `"transparent"`（抛 `ValueError: transparency is not allowed`），
  `LinkButton(hover=False)` 用 `T.COLOR_CARD` 代替。
- `IconButton` 是 `CTkLabel`，事件要用 `<Button-1>`，不能进 `get_text/set_command` 循环。
- `notify(master)` 用 `getattr(master, "notifier")`；传 `PageBase` 会新建 Notifier 并被 Scrollable 遮住，
  要传 `self.winfo_toplevel()`。
- `Alert` / `Confirm` / `Prompt` 是同步模态（内部 `wait_window`），在页面回调里弹会卡住调用栈，
  示例里改成页面内 `header.info` / 按钮文字反馈。
- 不要用 PowerShell `Set-Content` / `Out-File` 改源码（GBK 会读坏 UTF-8），只用 edit/write。
- `_src` 的 pyd 在示例进程开着时被占用，编译会「拒绝访问」，先关窗口。
- `Card.body` 是属性；`Switch(master, command, *, text=)` 第二个位置参数是 command；
  `ContextMenu.show(x, y, source=None)`；别调 `page.on_color()`（会写盘 window.json）。
- 文档构建会有 MkDocs 2.0 弃用提示（stdout 之外的 warning），别当成构建失败。

## 6. 下一步建议

1. 先删根目录 `ui_prefs.json`，`.gitignore` 加 `ui_prefs.json`。
2. 确认 `examples/shop_demo/` 与 `examples/字体.py` 是否要进仓库（当前未跟踪）。
3. 提交 0.19.0：`git add -A` 后提交，版本号与 CHANGELOG 已就位；提交前跑一遍第 7 节。
4. `docs/components/choices.md` 目前没有按钮组（`SideGroup`）小节，`LinkButton` / `IconButton` 的文档
   在 `buttons.md` 已补；`Timeline` 的新布局建议在 `feedback.md` 或 `misc.md` 提一句。
5. 后续若继续做示例，沿用第 4 节的卡片约定，别回退到 `under_code`。

## 7. 验收清单

1. `.venv\Scripts\python.exe -m compileall -q ctk_kit examples` 无输出。
2. `.venv\Scripts\python.exe -c "import ctk_kit; print(len(ctk_kit.__all__))"` → 157。
3. 起 `examples/basics/window.py`，逐页切一遍；重点看按钮 / 输入 / 选择切换 / 时间线 / 设置。
4. `mkdocs build --strict` 成功（有弃用提示属正常）。
5. `git status` 确认没有 `ui_prefs.json`、临时截图 / 脚本混进提交。
