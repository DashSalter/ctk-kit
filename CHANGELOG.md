# 更新记录

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## 0.22.3 — 2026-12-20

- 修复 `Spinner` 小数步进的浮点误差：按 `start` / `to` / `increment` 以及初始
  浮点 `value` 的小数位数确定精度，步进改用 `Decimal` 计算并按该精度规整，
  避免 `0.75` 连续减 `0.01` 得到 `0.23000000000000007`；整数模式仍返回 `int`。

## 0.22.2 — 2026-12-17

- 修复 `Scrollable(auto_hide=True)` 在指定较小高度（小于 `CTkScrollbar` 默认请求
  高度 200px）时滚动条反复显示 / 隐藏、画布与卡片高度来回跳变：滚动条与画布
  同处一个 grid 行，显示时会把行高撑到 200px，画布变高后内容又「放得下」触发
  隐藏，形成死循环。现将滚动条请求高度压到 1px，行高只由画布与外层尺寸决定，
  滚动条实际高度仍由 `sticky="nsew"` 拉满。

## 0.22.1 — 2026-12-17

- 修复下拉框、步进输入、日期时间、路径等输入类组件在 34px 高度下底边描边被内层
  控件遮住：内层输入区上下各留 2px；日期时间箭头高度收窄到 26px；默认输入高度
  统一为 34px。
- `CTkOptionMenu` 改为基于 `DropField` 的只读单选薄封装：复用当前下拉面板、
  chevron 箭头与展开动画，当前选中项带浅底高亮；保留 `variable` / `index()` /
  `state` / `configure()` / `cget()` 等原生接口。下拉页新增示例。
- 表格新增富单元格：列可配置勾选、图标、操作按钮等类型，支持 `cell_kinds` /
  `set_cell` / `on_cell_toggle` / `on_cell_action`，列拖动交换时同步类型；
  示例见「表格」页。
- 新增按钮组侧边栏组件 `SideGroupBar` 与独立示例：支持 `fg_color` /
  `set_background()`、箭头靠右、展开动画防撕裂。
- basics 侧边栏换成 `GroupedNav`：按钮组自动分组 + 图标 + 滚动，页面通过
  `PageSwitcher` 复用不重建，统一内容内边距，修复宽度设置与热模式整页重建。
- 纯展示 `Progress` 支持 `hint=True` 悬停气泡与全宽布局；新增「系统信息」示例
  （处理器 / 内存 / 显存 / 存储 / 系统信息五张卡片）。
- `set_loading()` 转圈缓动优化：每圈先慢、中间最快、再慢。
- 修复侧边栏按钮组展开区域出现多余底色：`parent_bg()` 遇到透明容器时向上查找
  不透明父容器。
- 默认配色更新为本地保存的调色板：滑动条、进度条、分段按钮、激活态与圆点等令牌。

## 0.22.0 — 2026-12-13

- 新增 `SplitButton` 复合按钮：左主操作 + 竖线 + 右箭头菜单，`ratio`（默认 0.7）
  控制主按钮占比；`variant="primary" / "secondary" / "danger"`，运行中可用
  `set_variant` / `set_style` / `set_size` / `set_width` / `set_height` /
  `set_ratio` / `set_items` / `add_item` 调整；点箭头开菜单，再点一下收起。
  示例见「按钮」页。
- 浮层的展开 / 收起动画抽成 `ctk_kit/_unfold.py` 的 `Unfold`：下拉、多选下拉、
  层级下拉、右键菜单、`Tooltip`、`Notifier` 共用同一套帧循环（展开 260ms
  淡入 + 下滑，收起 320ms 高度收回 + 尾段淡出），不再各自维护一份。
- 修复层级下拉展开分组时撕裂：窗口高度补间期间不再跟随指针重新摆放，行高按
  `_rows_height` 继续补间，展开结束再落位。
- 修复右键菜单第一项延迟出现 / 布局跳动：面板内部改成固定尺寸后直接 place。
- 输入框聚焦描边改为 340ms 渐变过渡，失焦对称还原（`_BorderFade`）。
- `Progress` 支持渐变：多传 `color2` 就从 `color` 横向过渡到 `color2`，分格 /
  条纹 / 带百分比 / 细线都适用；`set_colors(color, color2)` 运行中可换，
  `color2=None` 回到纯色。满 100% 默认不换色，需要时用 `full_color` 指定。
- `SeekBar` 继承同一套渐变能力。
- `RangeSlider` 支持 `color` / `color2` / `set_colors`：已选段横向渐变，两个圆球
  各自取所在位置的渐变色；禁用时强制纯色。
- 示例：「按钮」页新增复合按钮演示；「滑动与进度条」页新增拖动 / 区间渐变示例。
- 整理：`dropdown.py` 的窗口透明度逻辑改为复用 `_unfold.set_alpha`，删除重复的
  Win32 常量与函数。

## 0.21.1 — 2026-12-12

- 修复菜单子菜单闪烁：悬停「导出」这类带子菜单的行时，子菜单窗口被反复创建 / 关闭。
  根因是 `Toplevel` 建窗口触发嵌套悬停事件，让 `_open_submenu` 重入；重入时新窗口的
  `_popup` 尚未挂上，旧判断误以为「没打开」。新增 `_opening` 重入保护与
  `_close_if_away` 指针看守，建窗口期间复用同一个子菜单。
- 新增 `PageSwitcher` 页面切换器：把按钮组 / 分段 / 下拉接到同一组页面上，统一换页、
  状态同步；侧边栏接入。示例见「导航」页与 `examples/参考小示例/按钮组切换.py`。
- 菜单增强：菜单项支持左侧图标（`icon=`），`add_submenu` 支持图标与快捷键；子菜单
  箭头为快捷键让位；子菜单悬停离开后自动收起。
- 总览页改为全部组件目录表格（`Table` + `component_catalog()`），点行看说明。
- 设置页「透明色」改为任意色值选择（`ColorPicker`）。

## 0.21.0 — 2026-12-10

- 按钮加载态：新增 `set_loading(...)` / `set_loaded(...)` / `clear_loading()` /
  `update_image()`。`set_loading(img)` 隐藏原图标与文字、只显示加载图（旋转），
  完成后 `set_loaded(img, text)` 换成另一张图和新文字（收藏 → 已收藏），
  `clear_loading()` 恢复原状态。
- 新增 `SoftButton`：最小号按钮（灰字），`FlatButton` 同步收窄高度与内边距。
- 修复纯文字按钮文字偏上：`_create_grid` 的补边方向改为上补，label 垂直居中。
- `Segmented.set(..., silent=True)`：只改选中项、不触发 `command`；字体页初始化
  与「恢复默认」改用 silent，避免构造页面时误把全局字号缩放重置回默认值。
- 字体令牌：`tokens.FONT_MICRO` / `FONT_MICRO2` 按当前值登记进 `_FONT_BASE`，
  修复 `apply_fonts()` 一次调用就把微型按钮字号打回旧值的问题。
- 新增 `ctk_kit.catalog.component_catalog()`：组件英文名 / 中文名 / 一行说明，
  供基准页与组件索引使用。
- 新增 `ctk_kit.shape.Shape`：圆 / 方 / 三角等矢量形状，Pillow 4 倍画布抗锯齿。
- 新增圆角 / 圆形 `Image` 绘制（`core_rendering/rect_image.py`），加载图与头像
  在 Canvas 上不再出现方角。
- 新增内置图标 `Icon/loading.png`（`icon_names()` 自动收录）。
- 示例：新增「导航」「行为树」「简单布局示例」页；「按钮」页演示收藏按钮的
  加载态切换；移除「分页」示例页与旧「布局」示例；`benchmark_page` 的组件
  中文名改由 `catalog` 提供。

## 0.20.0 — 2026-12-06

- 性能：透明 / 无描边 / 方角的 `CTkFrame`、透明无描边的 `CTkLabel` 不再创建背景
  Canvas 与绘制引擎，直接用 Frame 底色和布局留白；需要时再按需补建，视觉不变
- 性能：控件未映射时跳过绘制，首次 `<Configure>` 拿到真实尺寸后只画一次，
  构造 + 布局的两次绘制合并为一次；Canvas 的 tag→图元 id、几何参数、根窗口
  查找均加缓存，减少重复 Tcl 调用
- 性能：纯文字按钮的文字直接画在 Canvas 上，去掉内部 `tkinter.Label`；
  89 组件基准页构建 891→589 ms（-34%），创建 280→110 ms（-61%），
  主题切换 28.4→16.6 ms（-42%），组件截图逐像素无差异
- 新增 `examples/benchmark_page.py`：逐组件创建 / 布局 / 主题切换 / 空闲 CPU
  基准，支持结果持久化与前后对比
- 新增 `ctk_kit.defaults` 全局默认值组，集中控制按钮、输入框等组件的内建默认样式，
  改一次后续新建的组件自动生效：
  ```python
  import ctk_kit as ctk
  ctk.defaults.BUTTON_PRIMARY["height"] = 44
  ctk.defaults.BUTTON_PRIMARY["corner_radius"] = 14
  ctk.defaults.BUTTON_SECONDARY["height"] = 34
  ```
- 新增「全局」示例页（原「主题」页扩展）：保留颜色取色器 + 预览区，新增
  「组件默认值」卡片——点预设按钮或改字典项后，下方预览区的按钮全部重建
  立刻看到效果；代码示例展示 defaults 的常见用法
- 新增全局字体切换：`ctk_kit.fonts.apply_fonts(family, scale=...)` 换字体族 / 字号缩放，
  窗口里已建好的控件立即跟着变（调用方自己用 `font=` 指定字体的控件不动）；
  `tokens.set_font_family()` / `tokens.set_font_scale()` 只改令牌；
  `fonts.families()` 拿系统全部字体，`fonts.common_families()` 只拿常用那十几个；
  示例新增「字体」页（下拉只列常用字体）演示临时换全局字体
- 新增 `PasswordEntry`：带「显示 / 隐藏」眼睛按钮的密码框，`eye=False` 时不建按钮；
  圆点大小用 `dot_size` 调（只改密文态字号）、圆点紧贴用 `dot_gap=False`、颜色用
  `dot_color` 换；旧版 `mask_size` 仍能传作为别名；符号用 `mask` 换
- `LinkButton` 默认改用正文文字色（原来默认主色），给 `tone` 才换成主色 / 灰 / 红
- 多选标签下拉的选中态改为「文字左侧的细条」：平时是灰条，选中变主色
  （原来整行淡青底），文字不会左右跳动；切换选中只刷条的颜色，不再重建
  整个面板
- 多选标签的标签样式改成次要按钮那种浅底白字（同 `SecondaryButton`，
  底色比输入框亮一档），不再是淡青底
- `TagSelectField` 的候选项细条可以外部拿到：`row_bar(value)` 返回对象随便
  改，另加 `bar_width` / `bar_color` / `bar_selected_color` 参数做持久样式
- 新增系统音效：`play_system_sound(name)` 播 Windows 自带提示音，
  `SYSTEM_SOUNDS` / `sound_names()` 列全所有可用音效，不打包音频文件
- 原 `examples/图标.py` 并进示例页：「图片」页最上面是图标网格（搜索、
  主题切换、点一下复制图标名），「杂项」页多了系统音效卡
- 输入框鼠标悬停时描边提亮一档（新增 `COLOR_BORDER_INPUT_HOVER`），移出恢复，
  禁用时不响应
- `Table` 不分页时只绘制视口内的行：1 万行从 2.1 秒 / 7.5 万个 canvas item
  降到约 20 毫秒 / 90 个 item，滚动、点击、`select()` 远处行都正常
- `LazyList` 虚拟模式的卡片会回收离视口太远的（保留视口前后各 64 张），
  滚到列表底部不再让几百张卡常驻内存
- 月视图日历改成「画布画日期 + 只在选中 / 今天 / 悬停的格子临时放按钮」：
  原来每月建 42 个按钮，现在建 1~2 个，创建耗时约降一半，悬停高亮仍是
  按钮自己画的圆角块；星期表头也一起画在画布上，和日期列严格对齐
- `LoadingOverlay` 的 logo 图按尺寸缓存，重复建遮罩不再重新读 PNG
- 勾选 / 单选 / 单选组的指示符改成图片渲染：Pillow 按 4 倍尺寸画圆角方框、
  圆环、对勾、圆点再缩到目标尺寸，边缘不再有阶梯；图片按外观缓存
- `RadioGroup` 新增 `vertical`（`True` 竖排，默认横排）、`gap`（选项间距，
  横竖都生效）、`text_gap`（圆圈和文字的距离）
- `Check` / `Radio` / `Checkbox` 新增 `text_gap` 参数，控制指示符和文字的距离
- 勾选 / 单选未选中时悬停，描边提亮一档（新增 `COLOR_BORDER_SUBTLE_HOVER`）；
  输入框悬停描边调暗（`COLOR_BORDER_INPUT_HOVER` 由 `#4a5162` 改 `#3d4452`）
- `Table` 悬停行提亮、选中行淡底 + 左侧主色竖条，表头悬停列也有底色；
  左右两侧细线改成贴边的一条线，不再被滚动条盖住
- 主题页取色器选的颜色不再被压暗：`App.apply_palette(updates, shade=False)`
  直接用原色
- 移除 `Carousel`（轮播）组件：条目、示例、文档一并去掉，需要时用
  `LazyList` / `Image` 自己拼

## 0.19.1 — 2026-11-30

- `Progress` 默认开启悬停提示：鼠标移到进度条上（或拖动把手）时浮出当前百分比，
  `hint=False` 可关掉；拖动过程中提示实时跟随指针
- `attach_menu` 的 `items` 支持子菜单简写 `(文字, [...])` 与 `"-"` 分隔线，
  和 `add_submenu` 写法一致
- 新增 `LinkButton`（无底色文字链接，`tone` 三档，`hover=False` 可关悬停底色）
  与 `IconButton`（纯图标按钮，`size` 是背景边长、`icon_size` 是图标边长，两者独立，
  `tone="danger"` 悬停淡红底；`set_icon` 可在收藏 / 取消这类场景切换图标）；按钮工厂支持
  `icon` / `icon_side` 直接传图标，运行中用 `set_icon` / `set_icon_side` 修改
- `SideGroup` 新增 `height`：传了按整体高度均分竖排的各项，横排减去留白就是行高
- `Timeline` 紧凑化：去掉撑高的默认轨道，行高降到 45–58 物理，竖线与圆点中心、
  标题中线对齐
- `Label` 支持 `icon` / `icon_size` / `icon_side` 直接传图标，和按钮参数一致
- 示例站 19 个页面统一成「`Card(inside_title=)` + 右上角 `code_button` + 说明并入代码注释」，
  卡片间距 15；「搜索框」从组件页移到输入页
- `examples/basics/demo.py` 改名 `code_block.py`；多级菜单示例并入菜单页

## 0.19.0 — 2026-11-29

- 新增内置图标 API：`icon(name, size, color=..., dark_color=...)` 按 alpha 染色后
  返回 `CTkImage`（深浅两版），`icon_names()` / `icon_path()` 用于列举和查找
- `register_icon(name, path)` / `unregister_icon(name)` 注册自定义图标，
  与内置重名时覆盖；内置 40 个图标
- `Icon/*.png` 写进 package-data，wheel 与 sdist 都会携带（已构建 wheel 验证）
- `ContextMenu` 子菜单项的展开箭头改用内置 `chevron-right` 图标（取不到时退回文字）
- `icon()` 染色改为输出 4 倍分辨率（以源图尺寸为上限），缩放交给 `CTkImage`，
  修掉 HiDPI 下 14px 图标被放大导致的模糊
- 修复 `ContextMenu` 分隔线在菜单底色上不可见：1px 高的 `CTkFrame` 圆角绘制
  不出坐标，改用原生 `Frame` 并把颜色调亮一档
- 下拉页的 `DropField` / `TagSelectField` / `TreeSelectField` 右侧三角改用内置
  `chevron-down` / `chevron-up` 图标，层级树分组行也用 `chevron-right` /
  `chevron-down`（缺图标时退回文字三角）
- `TagSelectField` / `TreeSelectField` 的箭头补上悬停底色，`Stepper` 的加减号
  悬停时铺淡底、线条提亮，和 `DropField` 的反馈一致
- 修复 `TagSelectField` 在较窄宽度下右侧箭头被标签 canvas 挤成 1px（甚至不显示）
- 修复 `SecondaryButton(border=True)` 的描边和底色几乎同色、看不出边框的问题
  （`COLOR_BORDER` 换成亮一档的 `COLOR_BORDER_STRONG`）
- `examples/图标.py` 改用 `icon()` / `icon_names()`，主题切换改为库支持的四种窗口主题
- 按钮页所有卡片改成一行一个按钮 + 可复制的调用示例；按钮文字与示例一致，
  尺寸只留代表性取值、禁用态只演示一个，并去掉重复的代码实现面板
- 示例站各页面去掉「查看实现」折叠面板，改成控件旁 / 下方的可复制调用示例
  （`examples/basics/demo.py` 提供 `side_code` / `under_code`），页面明显变短
- 设置页补上主题、玻璃、标题栏与窗口调试的代码示例；弹窗页示例变量统一用小写
- 示例站继续精简：描边 / 尺寸 / 输入高度等重复变体收成一组，用 `#` 注释
  说明其余取值；选择页补上 `Segmented` 字典写法；去掉输入页重复的
  「输入 + 下拉」卡片；弹窗示例补齐 4 个 `level` 和 3 个自定义按钮
- `Label` 新增 `copyable` / `copy_text`：点击或右键「复制」把文字写入剪贴板，
  复制后弹提示；`copy()` 也可直接调用
- 弹窗 API 统一成 PascalCase：`Alert` / `Confirm` / `Prompt`；旧的小写
  `alert` / `confirm` / `prompt` 保留为别名，文档和示例已改用新名字
- 新增 `SideGroup`：一组选项，选中项铺淡灰高亮、文字提亮，用一条主色细条
  标出位置，切换时高亮块和细条一起滑过去；`orientation="horizontal"` 时横排、
  文字居中、细条贴底且行高更矮，默认竖排、细条在左
- `Spinner` / `Stepper` / `Slider` / `RangeSlider` 的公开参数 `from_` 统一改名为
  `start`，去掉字符串末尾的下划线；旧名字不再保留
- `Spinner` 去掉 `as_int`：数字模式不再强制转整数，输入和步进按实际类型返回
  `int` / `float`，需要整数时由调用方自己 `int(spinner.get())`
- 新增 `SeekBar`：可拖动的进度条，固定 `handle=True` / `hint=True`，
  和展示型 `Progress` 分开命名；圆点和 `RangeSlider` 的圆球统一成「直径
  16px、中心 `COLOR_KNOB` + 2px 主色边」
- `Progress(handle=True)` 悬停时在鼠标处画一条暗色竖线，上方同时显示圆点值和
  鼠标位置的数值（不带 `%`）；鼠标压在圆点上时只留圆点提示
- `Progress` 的 `hint` 默认改为 `False`，普通进度条不再自动带悬停提示；
  拖动条按需传 `hint=True`
- 示例「滑动与进度条」页的拖动条改用 `SeekBar`，普通进度条仍用 `Progress`
- `RangeSlider` 支持悬停提示：同时显示左右两个圆球的数值（不做鼠标位置
  预览），`hint=False` 可关闭；提示小数位数由 `decimals` 参数控制，默认 `0`（只显示整数）；
  圆球改成和单滑块一样的实心 `COLOR_ACTIVE`，颜色统一
- 按钮页把基础 / 微型 / 描边 / 尺寸 / 禁用合并成一张卡；新增参数表与方法表，
  右键参数行改值（颜色取色面板、布尔开关、数字 / 文字输入框），右键方法行执行
- 新增「滑动与进度条」页：可拖动进度条与区间滑块单独一张卡，普通进度条、
  圆环进度分开展示；这两块从「杂项」「组件」页迁移，原页面只保留其余内容

## 0.18.0 — 2026-11-29

- `Table` 支持拖动表头换列顺序：按住列名左右拖，列定义与每行数据一起移动；
  拖边界仍是改列宽。新增 `on_columns_change(titles)` 回调
- `CrudTable` 自动同步拖动后的列：表单字段、`new_row` 与源数据一起重排
- 列拖动改为「指针进入另一列就交换」，并锁定刚交换过的区间，短列换到长列
  时不会因为列宽变化来回闪；没真正换过顺序不触发 `on_columns_change`
- `ContextMenu` 支持子菜单：`add_submenu(label, items)` 点一下或悬停再弹一级，
  可多层嵌套；`add_command("-")` 等同分隔线
- 修子菜单的一个错误：移到别的项再移回来时不再弹出（把 `visible` 属性当方法调用，
  并且关闭后的旧菜单对象被误判为仍然有效）

## 0.17.2 — 2026-11-29

- `CrudTable` 新增 `menu_hook`：每次右键弹出前收到 `MenuTarget(area, row, column)`，
  可据此给整表、表头列、数据行不同的菜单；新增 `reset_menu()` 与 `last_target`
- `Table` 新增 `column_at()` / `cell_at()` / `area_at()`，右键时可判断落在
  表头、单元格还是空白
- `attach_menu()` 新增 `before_show` 钩子，普通 `Table` 也能按落点重建菜单
- `examples/demo/表格右键菜单.py` 改为演示表头排序、行内复制、空白处整表操作
- 修复 `Tabs` 在部分 customtkinter 版本上因不支持 `segmented_button_font` 而报错：
  字体改为建好后设到内部分段按钮上

## 0.17.1 — 2026-11-29

- `CrudTable` 新增公开的 `menu` 属性：可在默认「向上添加 / 向下添加 / 编辑 /
  删除」后追加自定义命令，也可以 `clear()` 后完全替换
- 新增 `examples/demo/表格右键菜单.py`：普通 `Table` 用 `attach_menu`、`CrudTable`
  用 `menu` 扩展的完整示例

## 0.17.0 — 2026-11-27

- **破坏性变更**：移除 `Row.label()`，字段名改用 `FieldLabel` 自己 pack。
  原 `CTkEntry(row.label("用户名"), placeholder="用户名").pack(fill="x")` 改为
  `FieldLabel(row, "用户名").pack(side="left", anchor="nw")`，再把控件建在
  `row` 上 `pack(side="left", fill="x", expand=True, padx=(8, 0))`
- 同步迁移库内部（`crud.py`、`choices.py`、`dialog.py`）、示例与文档中的全部写法

## 0.16.0 — 2026-11-27

- 新增 `HotApp`：用法与 `App` 相同，只是窗口会监听自身源码文件；保存后重新
  执行场景代码并与上一版控件比对，参数变了的就地更新、多的删、缺的补，其余
  控件（含输入内容、滚动位置）保持不动
- `HotApp` 先在假控件上试跑一遍，新代码有语法或运行时错误时保留旧界面；
  语句结构大改或参数无法就地 `configure` 时自动整页重建
- 新增 `examples/demo/hot_scene.py`：用普通 `App` 写法演示热更新
- `PageHeader.info` 改为库里的 `Label`，现在支持 `set_text()`（`configure(text=...)`
  仍然可用）

## 0.15.1 — 2026-11-25

- `CrudTable` 不再显示条数提示，改为 `row_count()` 方法按需获取行数
- `CrudTable` 的 `rows` 支持直接传入 `conf_base` 的 `ListProxy`，增删改立即落盘
- `Table` 新增 `insert_row()` / `update_row()`；`CrudTable` 单行增删改改为局部重绘，不再整表重建
- `CrudTable` 新增 `rows()`，返回全部数据的文本副本

## 0.15.0 — 2026-11-25

- `Table` 支持行选中：新增 `command` 点击回调、`get_selected()` / `select()` /
  `clear_selection()` / `row_at()`，选中行用主色网点高亮；分页时下标始终是
  **全量数据**下标
- `Table` 拖动列边界改宽时，优先挤压右侧列：最右列先到最小宽度（60），
  再依次向左挤压；向左拖动时多余空间回到最右列
- 新增 `CrudTable`：在 `Table` 上内置右键增删改、自动表单和删除确认，
  数据就是一个 list，增删改直接作用在它上面
- 新增 `examples/demo/表格.py`：右键任意一行向上/向下添加、编辑、删除，
  取消不写入，保存后才插入

## 0.14.0 — 2026-11-25

- 新增示例：`examples/music_player` 本地音乐播放器（miniaudio + mutagen +
  conf_base 记住目录/音量）、`examples/demo/布局.py`（pack / grid 两种布局）、
  `examples/demo/图片背景.py`（`set_frost_backdrop(image=...)`）
- `bind_config()` / `unbind_config()` 补齐到所有取值型控件：`CompoundEntry`、
  `SearchBox`、`Stepper`、`Calendar`、`TimePicker`、`ColorPicker`、
  `TagSelectField`、`TreeSelectField`、`RangeSlider` 都直接在控件上调用
- `bind_config` 修复：`RadioGroup` 选中后能写回配置；区间滑块支持两个元素的
  `list` / `tuple`；整数配置可接受 `"30.0"` 这类字符串；解绑后恢复原有
  `command` / `on_change`（原来原回调为空时不会恢复）
- `PathField` 新增 `bind_config()` / `unbind_config()`：可绑定 conf_base 的
  `str` 配置项；键入、浏览、拖放选定的路径都会立即写回（`unbind_config()`
  会正确恢复原有 `on_change`）
- `Frame` / `ctk_kit.CTkFrame` 显式混入 `Chainable`：`pack()` / `grid()` /
  `place()` 的返回值标注成控件自身，`bar = Frame(page).pack(fill="x")` 之后
  IDE 能继续补全 `row()` 等方法（和 `Card` 的提示一致）
- `ctk_kit.CTkFrame` / `Frame` 新增 `row(index)`：和 `Card.row` 同一套写法，
  按编号取行、自动分配首/中/末行的上下边距；行缓存改成首次使用才建，
  子类不用再自己初始化
- `ctk_kit.CTkFrame` 现在是带 `row()` 的子类（顶层行为与原生一致，`Frame`
  继承它并保留透明底默认值）
- `PathField` 新增 `on_pick`：只在浏览对话框或拖放选定路径后触发，手工输入
  不触发，适合「选完路径就自动读取」；`set()` 也不会触发
- `Slider` 新增 `release_command`：松开鼠标时回调一次，适合「拖动时只预览、
  松手才真正 seek」这类场景
- `PieChart` 新增 `outer_labels`：在扇区旁显示「名称 + 百分比」并用引导线连到
  扇区，`set_outer_labels()` 可运行时切换；引导线走 Pillow 超采样，斜线没有锯齿
- `App.set_frost_backdrop()` 新增 `image` / `blur`：底层窗口可以显示一张图片
  （路径或 PIL 图），Pillow 先模糊，再由 DWM 合成到毛玻璃背景里；
  `color` / `alpha` 变成图片上的蒙层，`image=None` 恢复纯色
- `Segmented` 的 `values` 支持直接传字典（键为显示文字、值为数据），`get()`
  返回选中的值；新增 `get_label()`；`command` 改为收到分段控件本身，
  用 `widget.get()` 取值（破坏性变更，回调签名从 `command(value)` 变为
  `command(widget)`）

## 0.13.0 — 2026-11-22

- 链式布局集中到 `ctk_kit/chain.py` 的 `Chainable`：所有带交互的组件统一继承，
  `pack()` / `grid()` / `place()` 都返回控件自身
- 新增依赖 `typing_extensions>=4`（`Chainable` 返回的 `Self` 类型，兼容 3.9）

- 新增 `BarChart` 柱状图：单系列、逐柱配色、自动整齐刻度与网格、柱顶数值，
  鼠标悬停高亮柱子并弹出类别 + 数值气泡；颜色和字体跟随主题令牌；`set()`
  换数据只重画不重建控件。示例见 `examples/demo/柱状图.py`
- 新增 `LineChart` 折线图：多系列、平滑曲线、半透明面积、数据点圆点、图例，
  悬停显示对齐竖线和各系列数值气泡；纵轴按数据自动取范围，颜色和字体跟随
  主题令牌。示例见 `examples/demo/折线图.py`
- 新增 `ScatterChart` 散点图：横纵轴都是数值、多组散点、悬停显示坐标。
  示例见 `examples/demo/散点图.py`
- 新增 `PieChart` 饼图 / 环形图：扇区悬停高亮、右侧图例带百分比、`donut`
  控制内孔。示例见 `examples/demo/饼图.py`
- 新增 `RadarChart` 雷达图：多维度多系列、悬停查看某一维度上各系列数值。
  示例见 `examples/demo/雷达图.py`
- 图表图例圆点改用 Pillow 超采样绘制，边缘更干净；雷达图各系列填充改为
  逐层合成，重叠区域能透出下层颜色
- 删除 `get_value()` / `set_value()`：所有取值型控件统一用 `get()` 读、`set(...)` 写
  - `Check` / `Switch` 的 `get()` 直接返回 `bool`（不再返回 0/1）
  - `Radio` / `RadioGroup` 用 `get()` / `set(value)`
  - `RangeSlider` 用 `set(low, high)`（不再有 `set_value((low, high))`）
  - `Steps` / `Wizard` 用 `set(step)`
  - `bind_config()` 的读写与控件识别同步改用 `get()` / `set()`

## 0.12.4 — 2026-11-14

- `pack()` / `grid()` / `place()` 现在返回控件本身：`kind = DropField(...).pack(fill="x")`
  拿到的就是控件，可以直接继续 `kind.get()`（所有 ctk_kit 组件生效）
- 新增 `Row`：`Card.row()` 现在返回 `Row`，标签用 `row.label("昵称")`
  拿到标签右侧的容器，控件建在里面再 `pack`，不再需要 `row.add(...)`
- 新增 `RadioGroup`：一组 `Radio` 自动互斥，`get_value()` / `set_value()`
  直接读写，支持 `on_change` 与 `bind_config`
- 事件回调支持无参写法：`button.on_click(lambda: …)` 不用再写 `event`
  参数（`on_hover` / `on_scroll` / `on_resize` 等同理）
- `bind_config` 支持 `DatePicker` / `TimePicker`：配置项类型可以是
  `date` / `time` / `datetime` / 字符串
- `Table` 列定义可只写列名（`columns=["名称", "状态"]`，宽度自动分配），
  行数据可以直接传字典（按列标题取值）
- `DropField` 新增 `values` / `tags` 静态写法：`values=[...]` 直接给候选，
  `tags={"候选": ["标签", ...]}` 在候选行右侧显示标签；`values_provider` /
  `tags_provider` 仍可用，静态数据不必再包 lambda
- `DropField` 新增 `set_tag(value, tags)` / `set_tags(mapping)` / `clear_tags()`，
  面板开着时立即重铺；标签只影响显示，`get()` 仍只返回值本身；悬停时值、
  标签和中间空隙整行一起高亮
- `Checkbox` / `Check` 新增 `value` 参数：默认 `False`（不勾），`value=True`
  时初始就勾上，不用再建好控件后补 `set_value(True)`
- 新增 `OutlineButton`：空心底 + 1px 彩色描边，`tone="accent" / "neutral" /
  "danger"` 三套配色，`text_color` 可单独指定文字色；`toggle=True` 时点击
  保持高亮、再点取消；按钮示例页补了「描边按钮」卡片
- `LazyList` 新增 `on_load(已加载数, 总数)` 回调，每加载一批调用一次；列表
  示例页在列表下方实时显示「已加载 X / 共 Y 张」

## 0.12.3 — 2026-11-14

- `bind_config()` 支持范围扩展到文本区、步进、滑块、单选、下拉：9 类控件都能
  绑定到 conf_base 配置项，输入/拖动/切换立刻写回，配置变化也会回填控件

## 0.12.2 — 2026-11-14

- 新增 `bind_config()` / `unbind_config()` 与输入框、文本区、开关、勾选、单选、
  分段选择、下拉、步进、滑块上的 `bind_config()`：把控件绑定到 conf_base 配置项
  （`UiPrefs.nickname` 这种 `PropertyProxy`），建控件时读初值，输入/拨动/切换/
  拖动立刻写回配置，配置变化也会回填控件；字符串类控件只能绑 `str` 配置、开关类
  只能绑 `bool`/`str` 配置、步进/滑块只能绑 `int`/`float`/`str` 配置，类型不匹配
  会警告并跳过绑定，读写或类型转换失败只警告，不影响程序启动
- `Card` 新增 `inside_title` 参数：传了标题就画在卡片内部顶部，并带一条
  分隔线；不传时标题仍在卡片外面（`title=`）
- 新增 `ChildWindow` 子窗口：默认带系统标题栏，窗口本身就是内容容器（`body`
  返回窗口自己）；玻璃主题（`Frosted` / `Mica` / `Acrylic`）下同步挂玻璃，
  `Dark` 下用不透明深色底，`App` 切主题后自动刷新；Windows 11 上四角跟随
  系统圆角，`modal=True` 时锁住父窗口

## 0.12.1 — 2026-11-08

- 修复打包：`ctk_kit/logo/` 下的内置 logo（`logo.png`、各尺寸 PNG、`logo.ico`）
  现在会随 wheel 和 sdist 一起发布。此前 `package-data` 只声明了 `py.typed`，
  pip 安装后 `Sidebar(logo=True)`、`LoadingOverlay`、默认窗口图标会找不到图片
- 新增 `CompoundEntry` 前后缀复合输入框：`prefix=` / `suffix=` 可单独或同时传，
  固定文字画在输入框两侧；`get()` 只返回中间输入部分，`get_full_value()` 拼上
  前缀 / 后缀，`set_full_value()` 写入时自动剥掉匹配的固定部分
- 新增 `Accordion` / `AccordionItem` 手风琴：一组可折叠的分节，`mode="single"`
  单开互斥（点开一节自动收起其它节，也允许全部收起），`mode="multiple"` 多开；
  每节标题右侧可带 `detail=` 摘要，收起时也可见。`add()` 返回 `AccordionItem`，
  内容放进 `item.body`；支持 `expand(i)` / `collapse(i)` / `toggle(i)` /
  `collapse_all()` / `expanded_items()` / `set_mode()` 与 `on_change(index, expanded)`
  回调
- `Collapsible` 新增 `detail=` 参数与 `set_detail(text)`：在标题右侧常驻一行小字；
  不传时视觉与原来完全一致
- 新增 `DatePicker` / `TimeField` 的 `readonly` 参数与 `set_readonly(flag)` 方法：
  只读时不能键入、也点不开弹层，文字压灰、光标变普通箭头，`get()` / `set()`
  与显示值照常
- 同一套 `readonly` 接口铺到其余输入控件：`CTkEntry`、`SearchBox`、`PathField`、
  `Spinner`、`DropField`（`TextArea` 本来就有）。构造参数 `readonly=` 加
  `set_readonly(flag)` / `is_readonly()`；只读时键盘输入被拒、下拉与浏览按钮
  置灰点不开，而 `set()` 这类程序写入仍能生效（内部临时解锁再锁回）
- 调整 `DatePicker` / `TimeField` 的交互：三段平时可以直接键入（回车或失焦时
  解析、越界夹回），只有点右侧三角形才弹出日历 / 滚轮；`DatePicker` 输入框改成
  和 `TimeField` 一致的三段式（`2026 - 11 - 07`），不再显示「选择日期」占位文字
  （`placeholder=` 参数保留但不再绘制）
- 日期、时间弹层底色改成与下拉框、右键菜单一致（`#2B2B2B`）
- 新增 `theme.set_caption_buttons(window, visible=True, *, minimize=None, maximize=None)`、
  `App.show_window_buttons(visible)` / `show_minimize_button(visible)` /
  `show_maximize_button(visible)` 与对应的三个 `*_visible()`：隐藏 / 恢复系统标题栏右侧的
  最小化、最大化、关闭按钮（改 Win32 的 `WS_MINIMIZEBOX` / `WS_MAXIMIZEBOX` / `WS_SYSMENU`
  样式位后 `SetWindowPos(SWP_FRAMECHANGED)`，立即重画）。最小化、最大化各自单独一位，可以
  单独隐藏；关闭按钮与系统菜单绑定，只能随整组一起关。隐藏后仍可用 `Alt+F4` 关闭；示例
  设置页的「标题栏」卡片加了「显示窗口按钮」「显示最小化按钮」「显示最大化按钮」三个开关
- 说明：整组隐藏窗口按钮会清掉 `WS_SYSMENU`，Windows 随即不再绘制标题栏图标槽，
  左上角图标会跟着消失（写回 `WM_SETICON` 无效，属系统行为）；恢复整组按钮时
  会重新挂一次窗口图标，图标随即回来
- 新增 `Enablable.unlocked()` 上下文管理器：在只读控件上临时解除只读，退出时
  自动锁回。`CTkEntry.set()` / `append()` / `clear()`、`SearchBox` 与 `PathField`
  的写入都改走它，只读时程序代写内容不必自己切 `state`
- `Radio` 新增 `group=` 参数：同一组的单选项内部共用一个变量，自动互斥，不需要
  再自己建 `StringVar`；控件销毁时自动从组里移除。`variable=` 仍然可用
- 文档：`docs/components/` 下 15 份组件说明按「作用 / 参数 / 方法 / 示例」重写，
  每个组件配一张示意图（`docs/assets/guide-*.png`）；纯配色变体合并成一节，不重复
  介绍参数
- 打包：`conf_base` 从必需依赖移出，改为可选 extra `demo`。核心库本来就不含持久化，
  窗口大小 / 位置 / 主题要不要记、记在哪由使用方实现；只有示例的
  `examples/basics/window_state.py` 用它演示，装 `ctk-kit[demo]` 或单独
  `pip install conf_base` 即可
- 主题统一成四个名字：`Mica` / `Frosted` / `Dark` / `Acrylic`（`App.set_theme()` 不区分
  大小写，仍接受「毛玻璃 / 深空 / 亚克力」中文别名）。`set_theme()` 现在一次调用就把
  外观、玻璃开关、合成方式、tint、暗化系数改好，示例设置页的主题分段直接调它，
  不再自己拼 `set_glass_options` + `set_appearance_mode` + `set_backdrop`

## 0.12.0 — 2026-11-07

- 性能：首次切到某一页不再整窗冻结
  - `PageBase.cards_first` 默认改成 1：先出页头和第一张卡，其余卡按 12ms
    时间片分帧建，首帧从 0.6~1.7s 降到 30~190ms
  - 分帧改为「时间预算内连续建卡、每帧只刷一次」：原来每建一张卡就
    `update()` 一次整窗，比同步建还慢
  - 新增 `PageRebuilder.prewarm(names)` / `cancel_prewarm()`：把页面先建好但
    不显示；`SidebarNav` 切页后在空闲时按「相邻页 → 其余页」串行预建
  - `App.apply_palette()` / `reset_palette()` 只重刷可见页，被跳过的页在切
    过去时由 `theming.repaint_page()` 按颜色版本补齐（18 页全建后换色
    735ms → 134ms）
  - `Scrollable` 构造期的两次 `after_idle` 合成一次，自动隐藏滚动条的重算
    合并到同一帧
- 性能：关闭窗口不再逐控件销毁。`App.destroy()` 先 `withdraw` 让窗口立刻
  消失，再一次性销毁整棵控件树并 `quit()`：18 页全建（三千多控件）从约
  2.5s 降到 360ms
- 示例启动：遮罩里建「当前页 + 左右相邻」，其余页交给侧边栏后台串行预建；
  `CTK_DEMO_PAGES=组件,按钮` 只建指定页，`CTK_DEMO_NO_WARM=1` 只建当前页

- 新增 `ctk_kit.sugar`：把 `configure(...)` / `cget(...)` 收成短方法。
  - `enable()` / `disable()` / `toggle_enabled()` / `set_enabled(bool)` / `is_enabled()`：
    按钮、输入框、分段、开关、勾选、单选、三个下拉、步进器、滑块、范围滑块、
    搜索框、文本区、取色器都能直接禁用，不用再写 `configure(state="disabled")`
  - `set_xxx(value)` / `get_xxx()`：任意 `configure` 选项都能写成方法，
    例如 `btn.set_text("保存")`、`btn.set_fg_color("#ef4444")`、`btn.get_text()`；
    `set_xxx()` 返回控件自己，可以链式调用
  - 三个 mixin（`Enablable` / `Options` / `Textual`）可以混进自定义控件，
    继承后自动获得上面这些方法
- `inputs.Switch` 新增 `value=` 构造参数：`Switch(row, text="启用", value=True)`
  建出来就是打开的；新增 `set_value(bool)` / `get_value()`，读状态不用再靠 `get()`
  返回的 0/1。`Check` 同样新增 `set_value()` / `get_value()`（返回 `True` / `False`）；
  `get()` / `select()` / `deselect()` 保留为兼容别名，效果一样
- **所有带 `get()` / `set()` 的控件统一成 `get_value()` / `set_value(value)`**：
  开关、勾选、单选、分段、下拉、三选框、文本区、取色器、搜索框、步进器、滑块、
  范围滑块（传 `(下限, 上限)`）、进度、圆环进度、路径、时间/日期选择、标签页、
  步骤条都认这两个名字，写法只记一套
- `layout.FieldLabel` / `HintLabel` / `SectionTitle` 也支持 `set_text()` / `get_text()`，
  信息面板里值会变的那种标签直接用，不必再 `configure(text=...)`
- 事件也有方法名了：`on_resize` / `on_move`（背后同一个 `<Configure>`，按尺寸、
  位置分开判断）、`on_focus` / `on_blur` / `on_key` / `on_key_release` / `on_scroll`；
  `App` 另有 `on_close(fn)` 在关闭前回调，跑完仍走默认的存几何 + 销毁
- 窗口尺寸和位置也走方法：`App.set_size(w, h)` / `get_size()` / `set_position(x, y)` /
  `get_position()` / `center()`，不用再拼 `geometry("700x500+10+10")` 字符串；
  `get_size()` 按屏幕 DPI 换算，读出来和 `size=` 参数同一套单位
- `Bindable` 铺到 `inputs.CTkEntry`、`search.SearchBox`、`badge.Badge`，
  输入框实时筛选、徽标点一下就换状态都能用 `on_key_release` / `on_click` 写
- 新增 `layout.Label`（导出为 `ctk.Label`）：默认正文色，带 `set_text` /
  `on_click`，需要"点一下就跳转"的普通文字不用再摸原生 `CTkLabel` + `bind`
- 示例不再 `import customtkinter`：`examples/` 下所有文件只依赖 `ctk_kit`
- 默认主题改成 `mica`（黑灰、只糊壁纸）：`App()` 不传 `backdrop` 时窗口默认走玻璃，
  需要原先的不透明窗口请显式传 `backdrop="none"`
- 新增 `App.set_theme(name, color=None)` / `set_theme_color(color)` / `get_theme()`：
  一行切换 `frosted`（毛玻璃）/ `dark`（深空）/ `acrylic`（黑偏蓝）/ `mica`（黑灰），
  颜色可单独改，不用再自己拼 `set_glass_options(kind=..., backdrop=..., color=...)`
- 窗口外观拆成一组专用方法，都返回 `App` 可链式：
  `set_glass_kind` / `set_glass_state` / `set_system_backdrop` / `set_tint` /
  `set_tint_alpha` / `set_window_corners` / `set_border_color` / `set_caption_color` /
  `set_opacity` / `set_veil` / `set_extend` / `set_titlebar_glass` / `set_glass_dark` /
  `set_wca` / `show_titlebar_icon` / `show_titlebar_title` / `hide_frame_border` /
  `set_transitions`（设置页已全部改用它们；`set_glass_options(**kwargs)` 保留兼容）
- 新增 `Card.row(index=1, **options)`：按编号取/建行容器，同一编号复用同一个
  `Frame`，`ctk.PrimaryButton(card.row(1), "保存").pack(side="left")` 就行，
  不用先手写 `row = Frame(card)`；序号小的排在上面，行已存在时只更新显式传入的
  布局参数
- 示例新增 `examples/demo/`：按钮、输入框、开关、主题切换各一个文件
- 修复 `center=True` 在 125% 缩放下窗口偏右下：居中时把宽高换算成物理像素再算
  偏移，窗口中心现在和屏幕中心对齐

## 0.11.0 — 2026-11-06

- **破坏性变更**：`tokens` 只保留**一套毛玻璃配色**，颜色令牌从
  `(浅色, 深色)` 二元组改成 `"#RRGGBB"` 字符串（`ColorToken = str`）。
  `GLASS_COLORS`、`tokens._flatten_glass_colors()`、`theme.glass_tint()` 一并移除；
  `color_of()` 对字符串原样返回，对旧二元组取最后一项（兼容旧代码）。
  外观模式仍固定为深色，设置页的「毛玻璃 / 深空 / Acrylic / Mica」切换不受影响
- 新增 `ctk_kit.theming`：运行时换色。`apply_palette()` 改 `tokens` 全局值，并把
  已经存在控件的颜色属性同步换掉、就地重绘（之后新建的控件自动用新色）；
  `reset_palette()` 还原默认配色；`current_palette()` / `palette_changes()` 查看
  现状；`save_palette()` / `load_palette()` 读写整份调色板 JSON；
  `find_usage()` / `usage_summary()` / `describe_usage()` 查询某个令牌用在哪些
  控件上；`register_redraw()` 给自绘控件（canvas / Pillow）登记重绘回调
- `App` 新增 `apply_palette()` / `reset_palette()`：窗口级封装，`save=True` 时把
  覆盖写进状态存储（`read_palette` / `write_palette`），启动时在建控件之前恢复
- `ctk_kit.theme` 新增 `current_veil()`；`apply_backdrop()` 只在玻璃模式下把
  `COLOR_BG` / `COLOR_SIDE` 换成透明键色，切回不透明时还原基准色
- 毛玻璃模式下改「窗口底色 / 侧边栏底」不会破坏透明：令牌仍是透明键色，用户
  挑的颜色记为不透明模式的基准，切回不透明时生效
- 新增 `COLOR_PROGRESS`（「进度条前景色」）与 `COLOR_PROGRESS_TRACK`（「进度条背景色」）：
  进度条的已完成段和轨道拆成两个令牌，`Progress` / `RingProgress` / `ProgressBar` 用前者、
  `ProgressBar` / `Slider` / `RangeSlider` / `Progress` 的轨道用后者；改它不影响「选项主色」
- 新增 `COLOR_KNOB`（「选项辅助色」）：开关的圆球、`Check` 的勾、`Radio` 的中心点共用
  这一个亮色，主题页里可以单独调
- 新增 `COLOR_KNOB_HOVER`（「选项悬停色」）：鼠标移到开关 / 勾选框 / 单选框上时，圆球、勾、
  中心点换成这个色；主题页里它和「选项辅助色」排在同一行
- 新增 `theming.set_darken(factor)`：按系数统一压暗自定义颜色（只影响覆盖过的
  令牌）。示例的设置页在「毛玻璃」主题下传 `0.8`（自定义色实际显示暗 20%），
  切到“深空 / Acrylic / Mica”时传 `1.0` 还原，并把窗口整体透明度、背景层
  不透明度都拉满
- 示例新增独立的「主题」页（导航里可进）：放「主颜色」「选项主色」「选项辅助色」
  「选项悬停色」「进度条前景色」「进度条背景色」六项，选项三项并排一行、进度条两项
  并排一行，用途文字改成鼠标悬停时才显示；上方一块预览放主按钮 / 次按钮 / 窄输入框 /
  分段选择（开·关）/ 开关 / 勾选框 / 单选框 / 进度条，改完立刻能看到变色；
  「恢复默认配色」一键还原
- `choices.Check` / `choices.Radio` 新增 `apply_theme()`：按当前令牌重画勾选框 / 单选框
  （canvas + Pillow 画的，换属性刷不到）
- `misc.Progress` / `misc.RingProgress` / `inputs.Slider` / `range.RangeSlider` 新增
  `apply_theme()`：换完颜色立刻重画，不用再动一次数值。前两个在构造时把颜色烤成了
  字段，现在换令牌会重新求值（显式传了 `color=` / `track=` 的仍按传入值）
- `inputs.Segmented` 新增 `apply_theme()`：按当前令牌重刷底色、选中滑块与文字
- 换色时自动遍历控件树，调用每个实现了 `apply_theme()` 的组件（`Card`、`SidebarNav`、
  `StatusBar`、`Segmented`、`TimePicker` 等），所以 canvas / Pillow 自绘的组件也会
  立刻跟着变，不需要逐个登记 `register_redraw()`
- `Tooltip` 的浮层改成下拉面板 / 右键菜单同一套样式：底色用菜单面板的
  `#2B2B2B`，不再挂系统毛玻璃；默认字号 14px、内边距 `(14, 10)`，比原来的
  12px / `(10, 6)` 更松快。示例里的 `Tooltip` 演示从「组件」页搬到「提示」页
- `ColorPicker` 支持 `configure(command=...)` / `configure(value=...)`，和
  `Segmented` 等控件的用法一致
- `ColorPicker` 点击后**直接打开完整取色面板**，不再先弹一个 12 色的小色板；
  这 12 个常用色移到面板底部「取消 / 确定」左边的空白处作为参考色，点一下跳到该颜色
- `ColorPicker` 加右键菜单：点「复制颜色」把当前颜色写进剪贴板；
  「粘贴颜色」在剪贴板里不是合法颜色时自动灰掉（`#rgb` / `#rrggbb` 都认）
- 修复：`FlatButton` / `SoftButton` / `Avatar` 把令牌用 `color_of()` 求值成单色后
  再交给 CTk，导致这两个控件以前不跟随深浅切换；现在直接传令牌
- 修复：`StatusBar` 的 `_tone_color()` 还在对令牌做 `token[1]` / `token[0]`，单色化后
  会取到字符串的字符，改为直接返回令牌
- 修复：`Switch` 换色后不变——`self._photos` 按 `(选中, 悬停)` 缓存整张 `CTkImage`，
  颜色变了键没变导致命中旧图；新增 `apply_theme()` 先清缓存再重画

## 0.10.0 — 2026-11-05

- 新增 `App.set_window_debug()` / `window_debug()`：窗口级 DWM 调试项。
  `hide_frame_border` 写 `DWMWA_VISIBLE_FRAME_BORDER_THICKNESS`（37，Win11
  22H2+）去掉四周 1px 系统边框，不支持时 `window_debug()["frame_border_supported"]`
  为 `False`；`disable_transitions` 写 `DWMWA_TRANSITIONS_FORCEDISABLED`（3）
  关掉窗口出现 / 重建时的过渡动画
- 新增 `App.frame_bounds()`：`DWMWA_EXTENDED_FRAME_BOUNDS`（9），返回窗口含阴影
  的真实屏幕矩形，和 `winfo_rootx()` 那套客户区坐标对比能看出标题栏与边框的占用
- `ctk_kit.win32` 新增 `set_frame_border_thickness()` / `set_transitions_disabled()` /
  `extended_frame_bounds()` 与常量 `DWMWA_VISIBLE_FRAME_BORDER_THICKNESS`（37）/
  `DWMWA_TRANSITIONS_FORCEDISABLED`（3）/ `DWMWA_EXTENDED_FRAME_BOUNDS`（9）
- 示例设置页新增「窗口调试（DWM）」卡片：两个开关 + 一行「读取真实边界」，
  拨动即可看到效果；本机不支持 37 时自动提示
- 示例设置页「毛玻璃微调」的「底色」新增「白」：白色 tint 配高「压暗」就是
  白雾玻璃，背后内容只剩淡淡一层（DWM 的 tint alpha 删不掉模糊层，压不到全不透）
- `SidebarNav` 新增 `divider=True`：侧边栏与页面之间画一条 1px 竖线，底部留
  20 逻辑像素不贴边，切深浅外观跟着换色；传 `False` 不画
- 下拉 / 多选标签 / 层级树的面板在毛玻璃下改为真玻璃：先挂
  `acrylic_window(frame=True)` 再用 `popup.set_glass_geometry()` 校正客户区，
  不再是一块不透明的黑底；浅色外观的玻璃仍用普通实色卡片
- 新增 `App.set_frost_backdrop()` / `clear_frost_backdrop()` / `frost_active`：
  在主窗口下面垫一层「颜色窗口」（`ctk_kit.frost_layer.FrostLayer`），位置、
  尺寸、圆角跟随主窗口，`spread` 可再往外多出一圈；颜色走纯色块，`alpha`
  用 Tk 的 `-alpha` 控透明度。毛玻璃模式自动建一层默认底色（深色配黑、
  浅色配白）
- `ctk_kit.win32` 新增 `set_round_region()`：给窗口裁圆角矩形区域。
  `DWMWA_WINDOW_CORNER_PREFERENCE`（33）对无边框窗口不生效，底层颜色窗口
  只能靠它裁圆角
- `ctk_kit.inputs.Segmented` 新增 `set_enabled()`：禁用后不响应点击，底色
  退回输入框色
- 示例设置页「外观模式」改成浅色 / 深色 / 毛玻璃三项；毛玻璃下多出「启用
  背景颜色」「背景颜色」（黑、白、红、橙、黄、绿、青、蓝、紫九色）、
  「背景透明度」「背景尺寸」四行，未勾选时后三项禁用

### 破坏性变更

- 删除 `ctk_kit.preferences`（`WindowState` 与 `read_*` / `write_*`）：核心库
  不再内置任何持久化。`App` 新增 `state=` 参数，传一个带 `read_geometry` /
  `write_geometry` / `read_appearance` / `write_appearance` /
  `read_color_theme` / `write_color_theme` / `read_backdrop` /
  `write_backdrop` 的对象即可恢复原来的行为；不传则什么都不记，
  `remember_geometry` / `remember_theme` 随之失效。现成实现见
  `examples/basics/window_state.py`（`WindowStateStore`）

### 构建

- 核心模块 `win32` / `glass` / `frost_layer` 改为 **abi3 二进制**发布：源码放在
  私有的 `_src/`（`.gitignore` 忽略），仓库里只有 `ctk_kit/core/*.pyd` 与对应的
  `*.pyi`，和普通 Python 代码分开放。用 `python -m tools.build_core` 编译（Cython +
  `Py_LIMITED_API=0x03090000`），产物文件名不带 `cp3xx` 后缀，Python 3.9+
  都能加载；本地开发可以 `python -m tools.build_core --copy` 直接拷源码
- `ctk_kit/__init__.py` 在导入时检查三个核心模块，缺失时给出明确提示（当前
  Python 版本 / 平台 / 该跑哪条命令），而不是抛一句 `ModuleNotFoundError`
- `.gitignore` 的缓存规则由 `*.py[cod]` 改为 `*.py[co]`：原写法会把 `.pyd`
  一起忽略掉

## 0.9.2 — 2026-11-02

- `App` 新增 `remember_geometry=True`：关闭时用 conf_base 把窗口大小和屏幕
  位置写进 `~/.ctk-kit/window.json`，下次启动自动恢复；最大化/最小化关闭
  不覆盖上次的普通几何，配置损坏时回退到 `size`
- `App` 新增 `remember_theme=True`：记住上次选择的深浅外观与颜色主题，
  下次启动自动恢复；`set_appearance_mode()` / `set_color_theme()` 切换时
  写入配置，传 `save=False` 可临时切换
- 新增依赖 `conf_base>=0.5`（窗口几何与主题持久化）
- `PageRebuilder.build_all(progress=None)`：启动时逐页构建页面，可传
  `progress(done, total, name)` 驱动进度条；`cards_first > 0` 的页面会跳过，
  留到第一次切过去再建
- `PageBase` 新增 `cards_first`（默认 0）：页面声明 `3` 时启动跳过，
  `build_cards(area, builders)` 前 3 张同步、其余按 12ms 分帧；`when_built()`
  在队列清空后回调，示例的「组件」页用它把 `bind_events()` 放到建完之后
- 新增 `LoadingOverlay`：启动遮罩，大 logo + 说明文字 + 4px 进度条，
  `set_progress()` 驱动、`finish()` 撤掉；示例窗口启动时先盖遮罩再逐页构建
- 新增 `ctk_kit.styles`：把侧边栏、卡片、状态栏的颜色集中成样式表，
  `style_of(name, state)` 按当前外观解析，切主题时只 `configure` 换色
- `SidebarNav` / `Card` / `StatusBar` 新增 `apply_theme(mode)`：外壳控件原地
  换色，不销毁重建；`App.register_themeable(widget)` 可登记不在导航里的外壳
- `StatusBar.set_text(tone=...)` 的圆点颜色用 120ms 渐变过渡，级别切换不硬跳
- 新增 `paint.animate_color()`：任意控件颜色逐帧渐变，可取消
- 新增 `fonts.measure_text()`：按文字量宽，不触发几何重排；`Badge` 改用它
- `Table` 表头支持鼠标悬停高亮当前列、显示列边界；拖动列宽只改当前列，
  拖到表头右边缘就停、不再挤占其他列，数据区补列分隔线，列太窄时文字自动截断加省略号
- `Table` 新增 `page_size` 分页：只画当前页，底部复用 `Pagination` 显示总条数与页码；
  新增 `set_page()` / `set_page_size()` 与 `pages` / `page` 属性，`rows()` 仍返回全量
- `Scrollable` 默认 `auto_hide=True`：内容放得下时自动隐藏滚动条，滚动条 lane 提前预留，
  显示/隐藏不会挤动内容
- Windows 启动 / 最大化 / 还原时不再闪黑块：`App` 自动把 `TkTopLevel` 窗口类的
  擦除画刷换成 `COLOR_BG`，切主题时同步更新；新导出 `set_window_brush(window)`

- 新增 `Avatar`：圆形头像（文字或图片），右下角可挂在线状态点；
  圆形与状态点用 Pillow 4 倍超采样绘制，图片头像自动裁圆
- 新增 `Breadcrumb`：面包屑，最后一项当前页不可点，中间项悬停变色、点击回值；
  默认分隔符用 Pillow 画成折线图，边缘没有锯齿
- 新增 `Timeline`：纵向时间线，圆点与竖线串联，支持 `active` 高亮；
  圆点用 Pillow 4 倍超采样绘制
- 新增 `Skeleton`：骨架屏占位条，默认 650ms 呼吸，`start()` / `stop()`
- 新增 `Splitter`：可拖动分栏，左右 / 上下两种方向，夹最小尺寸
- 新增 `Popover`：点击控件弹出的浮动卡片，可放任意控件，点外面关闭
- 新增 `ColorPicker`：预设色板选色，带色块预览和 hex 显示
- 新增 `StatusBar`：底部状态栏，左侧状态点 + 文字、右侧补充信息
- 新增 `Carousel`：卡片轮播，左右箭头 / 圆点切换，可自动播放
- 新增 `TreeView`：树形表格（`ttk.Treeview`），配色按 tokens 调整，支持展开 / 收起与选中回调；
  展开三角用 Pillow 4 倍超采样画成实心三角，替换 clam 的细线空心三角
- 新增 `MenuBar`：顶部菜单栏，下拉复用 `ContextMenu`
- 示例窗「组件」页补第三档演示：头像、面包屑、时间线、骨架屏、分栏、浮动卡片、颜色、状态栏、轮播、菜单栏
- 树形表格示例从「组件」页移到「表格」页，和 `Table` 放一起
- 修 `Splitter` 拖动时手柄来回闪：拖动坐标误用了手柄自身坐标，改为相对分栏容器
- 修 `ColorPicker` 点右侧三角形打开后立刻关闭；三角形字号加大，
  指针还在控件上时不收起
- `SearchBox` 的内部输入框补上右键菜单（复制 / 粘贴 / 剪切 / 清空）
- `TreeView` 行高、字体、斑马纹与滚动条对齐 `Table`：表头 40 高、
  `COLOR_SOFT` 底、隔行淡底色、滚动条用 `CTkScrollbar`
- 新增 `Badge` / `Tag`：只读状态标签，`soft` / `solid` / `outline` 三种样式，
  支持语义色、计数和纯圆点状态；圆角背景用 Pillow 4 倍超采样绘制，边缘没有锯齿
- 新增 `Tabs`：页签视图，封装 `CTkTabview`，统一卡片底、描边和选中色
- 新增 `Calendar` / `DatePicker`：月历与日期选择；周一开始，今天描边、选中实心，
  `DatePicker` 用无边框弹层，贴边翻转、失焦收起
- 新增 `RangeSlider`：双滑块区间选择，两个圆球不会交叉，松手才回调
- 新增 `SearchBox`：带放大镜和清空按钮的搜索框，输入防抖（默认 300ms），回车立即触发
- 新增 `Steps` / `Wizard`：横向步骤条（完成对勾 / 当前数字 / 未开始描边）与分步向导，
  `Wizard` 每步内容由构建函数现建，底部自动带上一步 / 下一步 / 完成
- 示例窗「组件」页补第二档演示：页签、日期、区间滑块、搜索框、步骤与向导
- 新增 `Tooltip`：任意控件的悬停提示，支持延迟、动态文字、贴边翻转
- 新增 `Pagination`：页码条，自动折叠省略号、边界禁用、`command` 翻页回调
- 示例窗新增「组件」页：徽标与标签、悬浮提示、分页条三张卡片，每张都带「查看实现」代码块
- `SidebarNav` 新增 `hidden_pages`（只登记、不占导航位的页面）与 `footer`
  （底部按钮上方的自定义区域）；示例窗底部加账号头像行，点头像进入
  「个人中心」页（大圆头像 + 名称「加点盐」）
- 输入框默认带右键菜单：`CTkEntry` / `ToolbarEntry` / `FormEntry` / `TextArea` / `DropField`
  不用写任何代码就有「复制 / 粘贴 / 剪切 / 清空」，右键落在内层 canvas、文字上也照常弹出
  - 菜单项跟着控件状态走：没选中文字时「剪切 / 复制」灰掉，剪贴板里没有文本时「粘贴」
    灰掉，输入框为空时「清空」灰掉；只读文本区只剩可用的「复制」
  - `menu=True`（默认）挂默认项，`menu=False` 关掉，`menu=[(文字, 函数), ...]` 只用自己的项
  - 默认项顺序是「复制 / 粘贴 / 剪切 / 清空」
- 修右键菜单的「粘贴」位置：右键本身不会移动插入点，原来粘贴总落在上一次的光标处
  （常常是末尾），看着像「粘错地方」。现在弹菜单前先把插入点挪到点击处
  - 粘之前还会撤掉占位符、聚焦输入框：空框不会再出现「粘贴后混进 placeholder 文字」
  - 发 `<<Copy>>` / `<<Cut>>` / `<<Paste>>` 前把焦点还给输入框，点完菜单也能接着打字
- 修 `DropField` 底边描边在部分缩放下消失：`CTkFrame` 绘制时会把高度向下取整到偶数
  （`draw_engine` 的取整选项），控件物理高度是奇数时，最后那 1px 描边整条被裁掉——
  125% / 150% 这类缩放下很容易踩中。构造时关掉取整（`set_round_to_even_numbers(False, False)`），
  按真实高度画，四边与圆角都和原来一样平滑
- 新增 `attach_edit_menu(widget, items=None, *, preset=True, width=132, reset=False)`：默认菜单的底层函数
  - 返回 `ContextMenu`，挂上之后仍可 `add_command` 继续追加
  - 重复调用返回同一个菜单对象，这次传的 `items` 追加到已有菜单末尾；`preset` / `width`
    只在首次挂载时生效（之前重复调用会把 `items` 静默丢掉）
  - `reset=True` 丢掉现在这套重新挂一遍，用来把改乱的菜单恢复成默认四项
  - 单行、多行都行：内部自己找承载文字的 `tk.Entry` / `tk.Text`，`TextArea` 多包的一层也能认出来
- `attach_menu` / `attach_edit_menu` 改用 `add="+"` 绑定右键，不再覆盖控件上已有的绑定；
  同一个控件后挂的菜单替换先挂的，不会叠出两套
- `ContextMenu.add_command(..., enabled=...)`：传布尔或「收控件、返回布尔」的函数，
  弹出时按控件状态决定是否置灰；置灰项文字用 `COLOR_FAINT`，点了不执行，也不再回传 source
- `ContextMenu` 支持运行时增删改菜单项：`has_command(label)` 判断在不在，
  `remove_command(label)` 删掉第一项（顺手清掉因此孤立的分隔线），
  `rename_command(label, new_label)` 换文字但保留回调
- 示例窗「输入」页新增「输入框右键菜单」卡片（默认 / 自定义 / 关闭三种写法），
  「菜单」页补一张「输入框默认就带菜单」卡片：单行与多行输入框，外加
  「+ 插入时间戳」「改名」「删除」「恢复默认」四个按钮，演示增删改的实际效果
- 新增两种下拉样式，加上原来的 `DropField` 一共三种
  - `TagSelectField`：多选标签。选中的值变成圆角标签排进框里，点标签本身即可删掉；
    值不重复，已选中的项再点一次是取消选中；标签多了横向滚动、滚轮可滚，
    没有输入框；`get()` 返回列表，`command` 收到整个列表
    - 标签就是一个 `CTkLabel`：底色、圆角、文字在同一个控件上，里面不再套 ×；
      底色用 `COLOR_ACTIVE`、文字转白，和分段控件的选中段一致
    - 候选行和 `DropField` 用同一个做法：一行一个 `CTkButton`，高度 32、上下各留 1px、
      圆角 `RADIUS_SMALL`，三张下拉列表的行距一致
    - 已选中的候选行底色只比卡片色亮一点点（`#1b262b`），靠青色文字区分，
      选很多项也不会整块面板发亮
    - 候选超过面板高度时右侧出现细滚动条（`CTkScrollbar` + `style_scrollbar`），
      放得下时自动收起
  - `TreeSelectField`：层级树。数据是嵌套的 `("分组", ["子项", ...])` 元组，字符串等于叶子；
    分组节点只能展开 / 收起（右侧 `▶` / `▼` 跟着变），不可选中，子项逐级缩进；
    展开与收起只增删受影响的那几行、不重建整个列表，再重算面板高度与上下翻转；只有叶子能选
  - 两者共用新的 `ctk_kit/select.py` 里的面板实现（`_PopupPanel`），跟随窗口、贴边翻转、
    滚出可视区自动收起的行为与 `DropField` 一致
  - 两条下拉面板都补了前台判断：面板是 `overrideredirect` + `topmost`，切应用 / 切虚拟桌面 /
    换显示器时 `<FocusOut>` 不一定能收到，原来会有一段时间压在新窗口上面。现在每 60ms 的
    位置轮询里顺带问一次 `GetForegroundWindow`，前台不是本程序就直接收起；鼠标移到面板上
    也会再确认一次
- 示例窗新增「下拉」页（`examples/basics/select_page.py`）：单选 / 多选标签 / 层级树三张卡片，
  每张都带「查看实现」
- 三个下拉都支持禁用个别候选项：`disable(value)` / `enable(value)` / `is_disabled(value)` /
  `get_disabled()` / `set_disabled(values)` / `clear_disabled()`，构造时也能传 `disabled=[...]`
  - 禁用的项在面板里置灰、点击不响应；面板开着时改禁用集合会立刻刷新
  - 多选里如果某项已经在标签中，`disable()` 会顺手把它从标签里移除
- 新增 `Spinner`：带上下箭头的步进输入框，示例在「输入」页
  - 数字模式走 `from_` / `to` / `increment`，到边界停住；`as_int=False` 时返回 `float`
  - 列表模式传 `values=[...]`，上下箭头在备选文字里前后移动
  - 直接改数字后回车会夹回区间；箭头是 canvas 画的小三角，不依赖字体符号
  - 箭头先 pack，输入框后 pack，否则 `expand` 的输入框会把箭头挤成 5px
- 新增对话框：`alert` / `confirm` / `prompt` / `Dialog`（`ctk_kit/dialog.py`）
  - 无边框圆角卡片，没有系统标题栏
  - 模态：`grab_set` 挡住客户区输入，父窗口上临时绑 `<MouseWheel>` 拦住滚轮
    （CTk 的滚动走 `bind_all`，光靠 grab 拦不住）
  - 主窗口仍然可以拖，对话框跟着走：父窗口的 `<Configure>` 里直接重排、不隔帧——
    Windows 上 Tk 处理 `WM_MOVE` 时是同步分发 `<Configure>` 的，隔帧会退回主循环，
    拖动过程中就完全不跟手
    - 先按 `event.widget` 过滤掉子控件冒泡上来的事件：滚动页面时每帧几十个
      `<Configure>`，不过滤会跟着重排几十次
  - 打开期间临时 `-topmost`：无边框窗口不参与 WM 的层级管理，拖动主窗口时
    会被压到下面，看起来像「消失了」；关窗后恢复
  - 修拖动时对话框尺寸自增长：原来每帧读 `winfo_height()` 再 `geometry()`，
    高度会被自己的 geometry 反复放大（实测从 261 一路涨到 998）。首次定位时把
    尺寸存进 `_frame_size`，之后 `_reposition` 只用这个固定值，也不再碰
    `update_idletasks`
  - 位置夹在屏幕内，窗口拖到屏幕外也点得到
  - `level` 决定图标颜色（info / success / warn / error），`detail` 在正文下面补小字
  - `confirm` 返回布尔；`prompt` 返回字符串或 None；`Dialog` 按 `buttons=[(文字, 返回值)]` 返回被点的值
  - `danger=True` 让确认按钮变危险色
  - 示例新增「弹窗」页
- 程序图标：`App` 默认挂上内置 logo，标题栏左上角和任务栏都是它
  - `icon=True`（默认）用内置图；`icon=False` 不设；`icon="路径"` 用自定义 `.ico` / `.png`
  - 新模块 `ctk_kit/branding.py`：`set_window_icon(window)` 给任意窗口挂图标，
    `load_logo(size)` 拿一张缓存好的 `PhotoImage`（给 canvas / label 用），
    以及 `LOGO_PATH` / `ICON_PATH` / `logo_path(size)`
  - 资源在 `ctk_kit/logo/`：`logo.png`（1024 透明主图）、`logo-16…256.png`（预渲染小图）、
    `logo.ico`（多尺寸 Windows 图标）、`logo-source.jpg`（原始手绘图留档）
- `SidebarNav` 顶部大标题左侧显示内置 logo：`logo=True`（默认）/ `False` / 自定义路径，
  `logo_size` 控制边长（默认 32 逻辑像素）；切深浅色时跟着刷新背景
- `ImageViewer` 空状态默认画 logo：没图时中间显示图标，下面一行提示文字；
  `empty_image=False` 回到原来的纯文字
- 新增 `ctk_kit/misc.py` 里的 `Progress`：进度条的完整版  - 连续 / 分格（`steps`）/ 带百分比（`show_text`）/ 斜条纹（`striped`）/
    不确定态（`start_indeterminate()`）
  - `radius` 控制端点圆角，传 0 换成直角；`height=2~4` 就是细线样式
  - `handle=True` 在进度端画一个圆点把手，拖着就能改值
  - 把手不画背景色描边（会盖掉轨道、看起来像一圈黑框）；圆点位置夹在
    两端之内，拖到 0% / 100% 也不会被切掉一半
  - `color` / `track` 可单独换已完成色和轨道色
  - 绘制照 ttkbootstrap 的 `Meter` 做法：Pillow 在 3 倍尺寸上画圆角矩形和斜纹，
    再用 LANCZOS 缩回目标尺寸，圆角和条纹边缘是平滑的
- 新增 `RingProgress`：圆环进度
  - `ticks>0` 时环外画一圈刻度，走过的刻度用主色；有刻度时圆环自动往里收
  - `ring=False` 只画刻度、不画圆环本体（纯刻度圈），`ticks` 就是刻度密度，
    `tick_len` 控制刻度长度
  - 中心百分比可以关掉；尺寸由 `size` 固定
  - 同样走 Pillow 3 倍超采样，圆环弧线不再是 canvas 那种硬阶梯
  - 没装 Pillow 时退回 canvas 直角色块 / 硬边弧，功能照常
- 勾选框与单选圆点改用 Pillow 画指示符（`ctk_kit/choices.py`：`Check` / `Radio`）  - 4 倍尺寸画好再 LANCZOS 缩回，圆形和圆角方块边缘不再是一格一格的阶梯
  - `Checkbox()` 现在返回 `Check`，`radio_group()` 内部改用 `Radio`；两者都保留
    `get()` / `select()` / `deselect()` / `configure(command=...)`，调用方不用改
  - 没装 Pillow 时退回 canvas 画圆/方框
- 开关（`Switch`）改用 Pillow 4 倍超采样绘制轨道和圆球：不再依赖 canvas 的
  圆角矩形/椭圆图元，胶囊两端和圆球边缘的锯齿消失
  - `Switch` 从返回 `CTkSwitch` 改为自绘控件，`get()` / `select()` / `deselect()` /
    `toggle()` / `configure(command=...)` 保持兼容，调用方不用改
  - 尺寸仍是 36×18 的轨道、12 的圆球，`width` 语义不变
- `Spinner` 箭头改用 Pillow 图片（和 ttkbootstrap 的 Spinbox 一样用固定尺寸的
  caret 图）：canvas 画多边形时中点取整会让上下两个三角差 1px，图片没有这个问题
- 新增 `Stepper`：紧凑步进器 `[ − ] 当前值 ▾ [ + ]`
  - 左右两个按钮加减一步；点中间展开候选（复用 `_PopupPanel`）
  - `values` 给一组备选，或 `from_` / `to` / `increment` 走数值范围
  - `suffix` / `decimals` 控制显示；`get()` / `set()` / `command` 与 `Spinner` 一致
  - 示例「输入」页的步进卡片加了一行「紧凑」
- Pillow 改为必需依赖：`pyproject.toml` 的 `dependencies` 里加上 `pillow>=9`，
  原来的 `ctk-kit[image]` 可选组去掉（`pip install ctk-kit` 会直接装上）
- `divider` 加了 `text`（线中间带一行字）、`dashed`（虚线）、`color`（线色）三个参数；
  新增 `vertical_divider` 画 1px 竖线
  - 纯 tk 的线不认令牌里的 `(浅色, 深色)` 元组，内部统一先解析成当前色
  - 虚线用 canvas 画短线段，宽度变化时重画
- 示例窗新增「杂项」页（`examples/basics/misc_page.py`）：进度条五种形态 + 分割线四种样式；
  原来「选择」页的进度条挪到杂项页，滑块卡片也一并去掉（拖动演示由带把手的进度条覆盖）

## 0.9.1 — 2026-11-02

- 修 `DropField` 的候选面板在页面滚动时乱跑：原来靠顶层窗口的 `<Configure>` 跟随，
  而 Tk 会把子控件的 Configure 冒泡到顶层，滚动时被反复触发、面板越滚越偏、最后跑到窗口外
  - 窗口**移动**时面板立刻整体平移（尺寸没变说明只是挪位置）；窗口**缩放**时左边不动，
    只把越过右边 / 下边的部分裁掉——窗口右边界推过来时面板跟着变窄，不会被整块推走
  - 裁完连一行都放不下就收起；停手 300 ms 后按新尺寸完整归位一次
  - 判断依据是顶层窗口自己的 `<Configure>`，子控件冒泡上来的一律忽略
  - 页面滚动不会产生顶层 Configure，交给每 60 ms 一次的位置比对兜底
  - 下方放不下自动翻到输入框上方；上下都放不下就裁到可用高度并在面板内部滚动
  - 候选超过 8 项时面板内部滚动条生效（自己绑 canvas，不用 `CTkScrollableFrame`——
    后者 `bind_all` 会抢全应用的滚轮）
  - 控件被滚出可视区时面板自动收起，不再挂在窗口外
  - 窗户缩小时面板跟着收窄；窄到放不下一个面板时直接收起，不再硬塞到窗口左边缘
  - 窗口刚变尺寸的那一帧子控件还没重排完，位置对齐推迟到 `after_idle`，避免用旧坐标算错
- 右键菜单几处修正（`ContextMenu` / `attach_menu`）
  - 整个应用同时只留一个菜单：右键另一个控件时上一个自动收起（之前每个控件一个实例，
    连点三个按钮会叠出三个菜单）
  - `attach_menu` 新增 `deep=True`：连容器里的子控件一起绑。原来只绑容器自身和它露在外面的
    canvas，右键落在里面的文字上没反应、面板右侧的空白也点不到
  - 弹出位置改用 `winfo_pointerxy()` 取真实鼠标坐标，不再依赖 `event.x_root`——事件从
    内部 canvas 冒上来时那个值会偏，菜单会跑得离鼠标很远
  - 屏幕边界改用 `winfo_vrootwidth / vrootheight`（物理像素）。`winfo_screenwidth()` 是
    逻辑值（本机 1707，物理 2560），和指针坐标混用会算出「右边永远放不下」，菜单就被一路
    夹到左边；右边真的放不下时才翻到鼠标左侧，右边缘贴着鼠标
- 示例窗拖动窗口时不再卡顿：页面外壳改成用 `place` 管尺寸，拖动期间停止更新
  （相当于冻结布局），停手 320 ms 后再按新尺寸重排
  - 输入页实测每次 resize 从约 220 ms 降到约 70 ms；剩下的是 CTk 根窗口与侧边栏的固有重绘
  - 代价：拖动过程中内容保持原宽度（变宽时右侧露出底色），松手瞬间归位
  - 顺带记一笔：`place` 的 x / y / width / height 是屏幕像素，不会像 `wm geometry`
    那样被 DPI 缩放，混用会算错尺寸
  - 修外壳换成原生 `tk.Frame` 后切浅色主题内容区还是黑的问题：`tk.Frame` 的颜色写死在
    构造时不会跟外观走，切主题时要手动刷；页面容器的 `fg_color` 也从 `"transparent"`
    改成 `COLOR_BG`，否则透明查找链在原生外壳处断掉，CTk 拿不到颜色会退回深色

## 0.9.0 — 2026-11-01

- 新增 `Table`（`ctk_kit/table.py`）：带固定表头的表格
  - 表头和内容各用一块 canvas 自绘，配色全部从 `tokens` 取；不用 `ttk.Treeview`，
    因为它在 Windows 上走系统主题，表头、行、滚动条的配色没法跟深浅色对齐
  - `columns` 每项是 `(标题, 宽度, 对齐)`，宽度为 `None` 的列吃掉剩余宽度
  - 表头固定不滚动；行数超过 `max_visible_rows` 才出现滚动条，否则高度按行数自适应
  - 滚动条独占表格右侧一列，不压在内容上，并且跨表头与内容两行、从上到下铺满
  - 隔行淡底色、空数据居中提示、鼠标滚轮滚动
- 新增 `ImageViewer`（`ctk_kit/image_view.py`）：图片查看器
  - 滚轮以光标位置为中心缩放，按住左键拖动看局部，双击回到「适配窗口」；
    另有 `fit()` / `set_zoom()` / `zoom()` / `set_image()`，`on_zoom` 回调用来显示倍率
  - 只对「画布上看得见的那一块」重采样，渲染尺寸与放大倍率无关——否则放大到 8 倍
    会去生成一张上亿像素的位图，越放越卡
  - 缩小时用 LANCZOS、放大时用 BICUBIC；拖动时只平移已有的位图，挪到头了才重采样
  - `min_zoom` 默认 `1.0`，最小就是「适配窗口」，不会缩成一团小图；
    目标尺寸由取整后的源矩形反算，宽高比与原图严格一致
  - Pillow 成为可选依赖：`pip install "ctk-kit[image]"`。没装时 `import ctk_kit`
    照常可用，只有访问 `ctk_kit.ImageViewer` 时才提示安装
- 新增 `ContextMenu`（`ctk_kit/context_menu.py`）与 `attach_menu()`
  - `attach_menu(按钮, [("编辑", on_edit), ...])` 一行给任意控件挂右键菜单；
    回调接一个参数时，拿到的就是被右键的那个控件，额外传参用 `lambda btn: fn(btn, ...)`
  - 菜单不用 `tk.Menu`：无边框 `CTkToplevel` 铺底做 1px 描边、DWM 裁圆角，
    悬停色 `COLOR_SOFT_HOVER`，与下拉面板、提示浮窗同一套做法
  - 点中某项先关菜单再执行回调；点到外面、按 Esc、切走窗口（失焦）都会收起
  - 菜单开着时拖动或缩放主窗口，菜单按同样的位移跟着走
- 示例窗新增「菜单」页：挂菜单、回调拿控件、自己控制弹出时机，附示例代码
- 示例窗新增「表格」「图片」「选择」「展开」四页，都能 `python -m ctk_kit.showcase.pages.<名字>` 单独启动
- `pyproject.toml` 增加 `[project.optional-dependencies] image = ["pillow>=9"]`
- 新增 `Collapsible`（`ctk_kit/collapse.py`）：可折叠面板
  - 标题行常驻（`▼ 显示代码` / `▲ 隐藏代码`），点击向下展开 `body`，再点收起；
    收起时内容区完全退出布局，不会在卡片里留下一块空白
  - `collapsed_text` / `expanded_text` 分别控制两个状态的文字，`expanded` 可让面板默认展开，
    `on_toggle(expanded)` 拿到新状态
  - 另有 `expand()` / `collapse()` / `toggle()` / `set_expanded()` / `set_texts()`，
    标题那一行就是 `panel.button`，想换字号颜色直接改
- 新增 `PathField` / `DropZone` / `pick_path` / `has_dnd`（`ctk_kit/files.py`）
  - `PathField` 是「输入框 + 浏览按钮」，`mode="file"` 选文件、`"folder"` 选文件夹，
    选中后路径覆盖输入框内容；`accept_drop=True` 时文件/文件夹也能直接拖到输入框上
  - `DropZone` 是一个拖放区，松手回调路径，`mode` 可过滤文件/文件夹
  - 拖放依赖可选的 `tkinterdnd2`：`pip install "ctk-kit[dnd]"`；没装时按钮选择照常可用，
    `DropZone` 显示成不可拖的提示
- 示例窗「输入」页拆成「输入」「选择」两页：输入页只留文本框、文件与文件夹选择、
  拖入取路径、下拉、大文本；分段、开关、勾选、单选、滑块、进度条移到「选择」页
- 新增「展开」页：`Collapsible` 的基础用法、两个状态文字、嵌进已有卡片、默认展开
- 示例窗的按钮、输入、选择、表格、图片、提示、菜单七页，每块功能下面都多了一个
  折叠的「查看实现」：点开是这段控件的示例代码和参数说明，代码用 14 号等宽字体，
  高度按行数算，收起时只占一行标题
- `COLOR_ACTIVE` / `COLOR_ACTIVE_HOVER` 整体提亮一档：选中态（分段、开关轨道、勾选、
  单选、滑块、进度条）在深浅两套底色上都更容易一眼看出
- 新增 `COLOR_BUTTON_KNOB` / `COLOR_BUTTON_KNOB_HOVER`：开关圆球与它的悬停色单独可调
- `radio_group` 的 `border_width_checked` 从 6 改成 4：CTk 选中态画的是「粗环 + 中间挖空」，
  挖空直径 = 宽度 - 2×该值，取 6 时只剩 6px，150% 缩放下被取整成方块

## 0.8.1 — 2026-10-31

- `slider()` 的把手从 16px 收到 12px（`height=12`、`border_width=4`，轨道仍是
  4px）：正圆把手的直径等于控件高度，16 的圆点压在 4px 细轨道上偏重，看着比
  轨道抢眼；高度降下来后 `border_width` 要一起改，否则轨道会被压没
- README 的 `slider` 签名说明和「已知的坑」补上 `轨道 = height - 2 * border_width`
  这条换算，换把手大小时不会把轨道压没

## 0.8.0 — 2026-10-29

- 输入类控件（`toolbar_entry`、`form_entry`、`TextArea`、`DropField`）统一成
  「填充底 + 1px 描边」：`COLOR_INPUT` 从 `("#ffffff" / "#1d1f26")` 调到
  `("#eef1f6" / "#22242c")`，描边用 `COLOR_BORDER_INPUT`（浅 `#b0b9c6` / 深 `#343a47`）
  - 1px 的已知代价：Tk 的 canvas 不做抗锯齿，150% 缩放下竖直边和圆角会落在半格上
    被吃掉，深色主题下往往只剩一条水平底边、白主题下则是圆角偏淡。换来的是比 2px
    细，也不会再出现 0.7.0 那种对角两段粗、两段断的样子
  - 聚焦不再改描边宽度和颜色，`border_width` 恒为 1：宽度一变 CTk 会重排内部
    grid，文字会左右跳；一圈主色描边在输入状态下也显得吵
  - `COLOR_BORDER_INPUT` 与 `BORDER_FOCUS_WIDTH` 都保留，前者就是这圈 1px 的颜色，
    后者给 `bind_focus_border()` 的默认宽度
- `bind_focus_border()` 变成可选工具，库里的控件不再默认调用它；签名扩展为
  `bind_focus_border(widget, *, source=None, idle_color=None, width=BORDER_FOCUS_WIDTH, on_width=None)`
  - `source`：焦点事件不会从子控件冒泡到父控件，复合控件要把绑定目标指向真正的
    输入控件（`DropField` 那种场景），否则外框永远不变色
  - `idle_color`：失焦时的描边颜色，默认取控件底色
  - 聚焦/失焦只换 `border_color`，不改 `border_width`，内容才不会左右跳
- `DropField` 删掉 `_inset_children()`：描边宽度固定 1，子控件内缩常量 1 即可，
  不再需要随焦点切换重排
- `TextArea(bg_color="transparent")` 不再抛 `ValueError`：CTk 的 `border_color`
  不接受透明色，现在沿父链取第一个实色当填充色
- 示例「输入」页的提示文案、README 的边框三档与「已知的坑」同步改写

## 0.7.0 — 2026-10-29

- 新增四个选择类控件工厂（`ctk_kit/inputs.py`）：
  - `checkbox(master, text="", command=None, *, width=20, height=20)`
  - `radio_group(master, values, command=None, *, variable=None, gap=8)` → `(容器, StringVar)`
  - `slider(master, command=None, *, from_=0.0, to=100.0, steps=0, width=220)`
  - `progressbar(master, *, value=0.0, width=220, height=6)`
- `switch()` 新增 `text` 关键字参数（默认 `""`，保持原有「只有轨道」的观感）
- 选择类控件的配色约定：选中/已填充用 `COLOR_ACCENT`，未选中描边与轨道用
  `COLOR_BORDER_STRONG`，深色主题下不再是一排高饱和蓝
- `switch()` 的轨道从 `COLOR_SOFT` 换成 `COLOR_BORDER_STRONG`、把手换成
  `COLOR_MUTED`：原来的深色组合（`#22242c` 轨道 + `#131418` 把手）压在卡片
  `#181920` 上就是一团黑
- 新增令牌 `COLOR_ACTIVE` / `COLOR_ACTIVE_HOVER`（浅 `#1b94a7` / 深 `#3891a3`）：
  勾选、单选、开关、滑块、进度条、分段选中段的激活色都走它，比主色偏青一档、
  比输入框底色（深色 `#1d1f26`）明显亮；想换色只改这两个值
- 输入类控件的边框改用新令牌 `COLOR_BORDER_INPUT`（浅 `#aab2c0` / 深 `#3a4050`）：
  浅色下 `#e3e6eb` 贴在白卡片上几乎看不出边；而 1px 描边要想在圆角弧线上不被
  抗锯齿摊薄成虚线，边框色必须够深，所以单独给输入框一档更深的颜色。
  涉及 `toolbar_entry`、`form_entry`、`TextArea`、`DropField`
- 新增 `bind_focus_border()` 与令牌 `BORDER_FOCUS_WIDTH`（默认 2）：聚焦时边框临时
  加粗到 2px 并换 `COLOR_ACCENT`，失焦复原成 1px。1px 的聚焦色在圆角两端接不上，
  2px 才闭合成一个圈；四个输入类控件都绑了它
- `DropField` 的子控件内缩量保持 1（= `border_width`），聚焦加粗到 2 时同步内缩到 2，
  否则 `CTkEntry` 会压住外框描边，边框一段粗一段断
- `segmented()` 的选中段改用 `COLOR_ACTIVE`，与开关、勾选、单选、滑块、进度条
  的激活色统一：选中段文字自动切成 `COLOR_ACCENT_TEXT`、其余段回到 `COLOR_TEXT`
  （`CTkSegmentedButton` 只有一份 `text_color`，青底和浅底没法共用同一种字色，
  所以在 `set()` 与点击回调里分别重设）
- 移除令牌 `COLOR_SEG_SELECTED`：分段控件的选中态已经并入 `COLOR_ACCENT`
- 示例「输入」页补三节：勾选框、单选组、滑块与进度条（滑块拖动联动进度条）
- `TextArea` 的滚动条改用统一令牌：`scrollbar_button_color` / `scrollbar_button_hover_color`
  取 `COLOR_SCROLLBAR` / `COLOR_SCROLLBAR_HOVER`，并补上 `SCROLLBAR_WIDTH` 宽度与
  `SCROLLBAR_SPACING` 间距，和 `scrollable()` 的滚动条完全一致
- 新增 `style_scrollbar(bar)` 与令牌 `SCROLLBAR_SPACING`（默认 4）：`CTkScrollbar`
  的滑块宽度 = 宽度 − 2 × 间距，`CTkTextbox` 内部的滚动条间距是 0，所以同样的
  `width=12` 在文本区里会画成 12 宽的粗条、在滚动容器里才 4 宽。两处现在共用
  `style_scrollbar()`
- README 补四个工厂的签名与配色说明；「已知的坑」补 `CTkSlider` 的细轨道靠
  `border_width` 缩出来这一条

## 0.6.0 — 2026-10-29

- 新增 `ctk_kit/pages.py`：`PageRebuilder`
  - 管理「同一个容器里叠放的多个页面」，按需建页、切页、按当前外观重建某一页
  - `switch(mode, window=...)` 一行完成「切全局外观 + 重建当前页 + 其余页标记过期」
  - 其余页在 `show(name)` 时补建；重建走「先建后销」，避免 `bind_all` 把事件
    派发给已销毁的控件；重建后补 `update_idletasks()`，新页一步到位
  - 可选 `on_hide` 钩子，页面被切走时调用
- 新增 `theme.apply_appearance_fast(mode, *, window=None)`
  - 切外观时跳过「一次性重绘所有已注册控件」（省掉约 380 ms），
    对应控件由调用方自己重建
  - 传 `window` 时一并刷新窗口底色与标题栏，并绕开 CTk 的
    `withdraw()` / `deiconify()` 与焦点回填（闪屏、`bad window path name` 的来源）
- 新增 `theme.set_titlebar_dark(window, dark)`：直接用 `DwmSetWindowAttribute`
  设标题栏深浅色，不改变窗口显示状态（仅 Windows 生效）；Windows 11 22H2+ 上
  还会给标题栏、边框、标题文字上色
- 新增 `theme.repaint_window(window, mode)`：只让窗口自己重绘一次，不碰子控件
- 新增 `theme.recolor_tree(widget, bg)`：把侧边栏、状态栏这类容器的父底色统一
  刷成新值，并让子树里的 CTk 控件按新外观重绘（`CTkButton` 的 `_bg_color` 是构造时
  从父容器取死的，只改父容器会留下一圈颜色不对的方块）
- 新增 `examples/fast_theme.py`：最小可运行接入示例（两个页面 + 切换按钮）
- 修复：`segmented()` 的容器底由 `COLOR_INPUT` 改成 `COLOR_SOFT`——浅色下
  `COLOR_INPUT` 和 `COLOR_CARD` 都是 `#ffffff`，分段控件会和卡片同色、看不出边界
- 修复：`set_titlebar_dark()` 除了深浅色模式，还会用 `DWMWA_CAPTION_COLOR`
  （`35`）/ `DWMWA_BORDER_COLOR`（`34`）/ `DWMWA_TEXT_COLOR`（`36`）给标题栏、
  边框、标题文字上色；只设深浅色模式时浅色标题栏会和内容区几乎同色
- 新增令牌 `COLOR_TITLEBAR`（浅色 `#e8ebf1` / 深色 `#1c1e25`）：标题栏专用色，
  刻意比内容区和侧边栏都亮一档，深浅两套都能看出「顶栏」这一层
- 调整 `COLOR_SEG_SELECTED`（浅 `#dbe6fb` / 深 `#3a5a95`）：原来的深色值 `#1b2a44`
  比容器还暗，「哪一段被选中」看不出来；现在深色下选中段明显亮一档
- 改进切主题的观感：`PageRebuilder.switch()` 支持 `before_rebuild` / `after_rebuild`
  钩子与 `defer`；示例窗口采用最简单的一版——一次同步做完（全局配色 → 窗口底色 →
  当前页整块重建 → 侧边栏），屏幕只在结束时重绘一次，不会出现「底色变了、卡片
  还是黑的」半新半旧；修复切主题时中间一大块仍停在旧底色的问题（透明容器的
  `bg_color` 是构造时取死的）
- 改进：`recolor_tree()` 新增 `deep=False`，只刷直接子控件（侧边栏 41 个控件
  46 ms → 13 个 24 ms）
- 修复：侧边栏底部「设置」按钮属于第二层容器，切主题后没被刷到、会留一块深色
- 修复：列表页徽标（`账号`/`恢复码`/`密钥`）原本用 `COLOR_SEG_SELECTED` 做底，
  深色下提亮后变成蓝底蓝字；改用 `COLOR_SOFT`
- 修复：侧边栏选中项改用主色实底 + 白字（原来用 `COLOR_SEG_SELECTED` 底 +
  `COLOR_ACCENT` 字，深色下蓝底蓝字）
- 示例窗口与 `examples/fast_theme.py` 启动时也会调一次 `set_titlebar_dark()`
- 示例窗口改用上述 API：`ShowcaseApp` 的页面管理交给 `PageRebuilder`，
  删掉 `_apply_global_appearance()`、`_rebuild_page()`、`_stale` 等私有实现
- README 新增「切主题不卡」一节，给出第三方程序的完整接入示例

## 0.5.0 — 2026-10-29

- 示例拆包：`ctk_kit/showcase.py` 变更为 `ctk_kit/showcase/` 包，十个页面各自成文件
  - `ctk_kit/showcase/pages/` 下每页一个模块（`overview` / `foundation` / `buttons` /
    `inputs` / `layout` / `notify` / `listing` / `theme` / `form` / `settings`）
  - 每个模块都能单独启动：`python -m ctk_kit.showcase.pages.buttons`
  - 公共辅助移到 `shell.py`（含 `run_page` 单页启动器），页面清单与假数据移到 `data.py`
  - `ctk-kit-showcase` 与 `python -m ctk_kit.showcase` 仍打开全部十个页面，`--page` 参数不变
- 修复 `ShowcaseApp.toggle_appearance()` 传 `"Light"` / `"Dark"` 导致切换后总是深色
  （`apply_appearance` 只认小写 `"light"`）
- 修复切换深浅色后页面配色错乱（浅色背景配深色卡片、深色文字压在深色底上）
  - 切换后立刻重建当前页；其余页记成过期，切过去时（`show_page`）再按新外观重建
  - 重建走「先建新页、再销毁旧页」：页面里有 `CTkScrollableFrame` 的 `bind_all`
    全局绑定，在按钮回调里当场销毁页面会让事件继续派发给已销毁的控件
    （`bad window path name`）
  - 切主题提速：先清空 `AppearanceModeTracker.callback_list` 再调
    `ctk.set_appearance_mode()`，跳过「一次性重绘 1500+ 个控件」的 380 ms，
    只重建当前页；拿不到内部表时自动退回官方做法
  - 侧边栏跟着重设底色：`CTkButton` 的 `_bg_color` 在构造时从父容器取死，只调
    `_set_appearance_mode` 会留下颜色不对的方框
  - 修复切主题时抛 `_tkinter.TclError: bad window path name ...`：`CTk._set_appearance_mode`
    会记下当前焦点控件、`after(1, widget.focus)` 还回去，而那个控件已被重建销毁；
    现在临时打开 `_deactivate_windows_window_header_manipulation` 跳过这段
  - 修复切主题时整窗闪一下（像盖了层遮罩）：同上，不再 `withdraw()` /
    `deiconify()`，标题栏颜色改用 `DwmSetWindowAttribute` 直接设
  - 重建页面后补一次 `update_idletasks()`，新页直接按正确尺寸出现
- 提示条改成「每条一个无边框小窗口」：与下拉面板同一套做法，窗口由系统裁成圆角，
  圆角以外不绘制，压在页面卡片上不再露出一圈深色底或黑角
  - 描边改成「底色环 + 内容内缩 1px」，四边宽度一致、圆角处连续不断
  - 两种形态统一用 `RADIUS_SMALL` 的小圆角（贴近 Windows 系统圆角），
    `pill` 不再画成胶囊形，四角不会再被裁出豁口
  - 圆角统一交给 DWM 抗锯齿绘制；设置前先清掉旧 region，避免重排后圆角
    被残留 region 挡住又变回直角
  - 裁剪半径与描边环圆角对齐，直边不会被切掉一条
  - 位置按 `master` 的屏幕坐标计算，主窗口移动 / 缩放时跟着边缘走
  - 同一位置最新的提示离边缘最近，其余向里堆叠
  - 超过 `max_visible` 时先关最旧的再重排，位置一步到位，不再出现
    「新卡片闪一下 / 留下一个空框」
  - 出现与消失各约 80ms 淡入淡出，不再突兀
  - 不再全局置顶：提示挂成主窗口的附属窗口，切到别的应用或最小化主窗口时
    一起隐藏，不会一直浮在最前面
- 移除自动化测试套件：删除 `tests/`、`pyproject.toml` 的 `test` 可选依赖与 pytest 配置；
  CI 只保留构建与导入自检，界面改动以单页启动人工验证为准

## 0.4.0 — 2026-10-29

- 新增 `Notifier`：浮在窗口顶部或底部的提示条，不占布局
  - 四种级别 `info` / `success` / `warn` / `error`，颜色取 `tokens.STATUS_COLORS`
  - 两种形态：`pill` 一行胶囊、`card` 带状态图标、标题、正文与关闭按钮
  - 两个位置：`top` / `bottom`，贴边 16px，窗口缩放时跟随；同一位置向下堆叠
  - 默认停留胶囊 2.6 秒、卡片 4.5 秒；指针悬停暂停计时；`duration=0` 常驻
  - `max_visible`（默认 3）限制同位置条数，超出时最旧的先关掉
  - `dismiss()` / `clear()` / `count()` 手动管理，`on_close` 回调
- 新增便捷函数 `notify(master, message, **kwargs)`：按窗口缓存 `Notifier`，连续调用自然堆叠
- 示例新增「提示」页（十个页面）：四种级别、两个位置、两种形态、组合、
  堆叠与常驻，以及只读的用法代码示例

## 0.3.0 — 2026-10-28

- `LazyList` 新增 `item_height` 参数：开启虚拟滚动，只布局视口附近的卡片，
  滚出视口的卡片保留在内存里复用、不销毁，滚回来直接重新布局
- 示例列表页改用虚拟滚动（120 条数据只渲染视口附近的卡片）
- 窗口缩放合并成一次布局，虚拟列表拖动窗口时不再反复重排
- 修复虚拟滚动在 DPI 缩放下滚动错位（CTk 的 `place` 会按窗口缩放放大坐标，
  内层总高要乘同一个系数）
- `TextArea` 新增 `bg_color` / `text_color` 参数：内部底色默认仍是输入框色，
  当日志面板显示时可传 `COLOR_CARD` 或 `"transparent"` 与所在卡片融合
- 示例随 wheel 发布：新增 `ctk_kit/showcase.py` 与 `ctk-kit-showcase` 命令，
  `pip install ctk-kit` 之后直接运行 `ctk-kit-showcase` 就能看九个示例页；
  仓库里的 `examples/showcase.py` 改为转发到 `ctk_kit.showcase:main` 的薄壳

## 0.2.0 — 2026-10-28

- 新增 `TextArea`：带占位符、字数统计与只读模式的多行文本区
- 示例输入页增加大文本演示（普通备注 + 只读日志）
- 示例底栏改为「设置」入口，新增设置页：浅色 / 深色切换、版本与运行环境
- 下拉面板改用 DWM 圆角（Win11）、`SetWindowRgn` 兜底，面板边框沿窗口弧线走
- 下拉面板跟随主窗口移动与缩放，字段隐藏或窗口最小化时自动收起
- 滚动容器滚轮加快：`CTkScrollableFrame` 每格 60px，`LazyList` 每格 60px
- 修复 `LazyList` 滚轮一格跳半屏：canvas 的 `yscrollincrement` 定为 1，单位即像素
- 测试：新增 `tests/test_text.py`，设置页、下拉圆角与滚轮步长补用例

## 0.1.0 — 2026-10-28

首个版本。

- 设计令牌：24 组深浅色颜色、7 档字体、圆角与间距常量
- 组件：主/次/危险按钮、卡片小按钮、输入框、分段选择、开关、自绘下拉
- 布局：页头、节标题、卡片、分隔线、字段标签、说明文字、空态、滚动容器
- `LazyList`：分批渲染的懒加载列表，卡片工厂可替换
- 示例：`examples/showcase.py` 九页全组件展示（运行 `python examples/showcase.py`）
- 测试：pytest 套件，覆盖令牌、主题、按钮、输入、下拉、布局、懒加载列表与示例页
