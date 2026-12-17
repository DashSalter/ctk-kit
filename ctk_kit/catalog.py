"""组件目录：所有公开组件的英文名、类对象、中文名与一句话说明。

给基准测试、组件索引这类工具用；``component_catalog()`` 每次返回一份新的
字典，改它不会影响全局。
"""

from __future__ import annotations

from typing import Any

__all__ = ["component_catalog"]

#: (英文名, 中文名, 说明)；顺序即目录里的顺序。
_COMPONENTS: tuple[tuple[str, str, str], ...] = (
    # —— CustomTkinter 原生 ——
    ("CTkButton", "基础按钮", "CustomTkinter 原生按钮，自带圆角与悬停样式"),
    ("CTkCheckBox", "基础复选框", "原生勾选框，带文字与对勾"),
    ("CTkComboBox", "基础组合框", "原生「输入框 + 下拉箭头」组合框"),
    ("CTkEntry", "基础输入框", "原生单行输入框"),
    ("CTkFrame", "基础容器", "原生圆角容器"),
    ("CTkInputDialog", "输入弹窗", "原生单行输入弹窗，会阻塞调用"),
    ("CTkLabel", "基础标签", "原生文字 / 图片标签"),
    ("CTkOptionMenu", "基础选项菜单", "只读选项菜单，复用 ctk-kit 下拉面板与箭头"),
    ("CTkProgressBar", "基础进度条", "原生横向 / 纵向进度条"),
    ("CTkRadioButton", "基础单选", "原生单选按钮"),
    ("CTkScrollableFrame", "基础滚动容器", "原生带滚动条的容器"),
    ("CTkScrollbar", "基础滚动条", "原生滚动条，可单独摆放"),
    ("CTkSegmentedButton", "基础分段", "原生分段按钮，支持纵向排列"),
    ("CTkSlider", "基础滑块", "原生滑块，可显示数值"),
    ("CTkSwitch", "基础开关", "原生开关"),
    ("CTkTabview", "基础标签页", "原生带内容区的标签容器"),
    ("CTkTextbox", "基础文本框", "原生多行文本框"),
    # —— 文字 / 标签 ——
    ("Label", "标签", "带设计令牌颜色的单行文字"),
    ("FieldLabel", "字段标签", "表单左侧的字段名，固定宽度"),
    ("HintLabel", "提示标签", "次要说明文字，使用柔和色"),
    ("SectionTitle", "分区标题", "卡片内部的分区小标题"),
    ("PageHeader", "页面标题", "页面顶部大标题 + 右侧信息位"),
    ("Badge", "徽章", "小号状态标记，可放数字或短文字"),
    ("Tag", "标签块", "圆角标签，可带颜色区分分类"),
    ("Avatar", "头像", "圆形头像，支持文字或图片"),
    ("Shape", "形状", "圆 / 方 / 三角等矢量形状，可调尺寸、颜色与描边"),
    ("PageSwitcher", "页面切换器", "把按钮组 / 分段 / 下拉接到一组页面上，统一换页"),
    # —— 按钮 ——
    ("PrimaryButton", "主按钮", "主色实心按钮，用于页面主要动作"),
    ("SecondaryButton", "次按钮", "中性色按钮，用于次要动作"),
    ("DangerButton", "危险按钮", "红色按钮，用于删除等危险操作"),
    ("OutlineButton", "描边按钮", "透明底 + 描边，强调程度低于主按钮"),
    ("SoftButton", "柔和按钮", "浅色底的低强调按钮"),
    ("FlatButton", "扁平按钮", "无底色的文字型按钮"),
    ("LinkButton", "文字链接", "看起来像链接的按钮"),
    ("IconButton", "图标按钮", "只显示图标的方形按钮"),
    # —— 输入 ——
    ("FormEntry", "表单输入框", "带字段名的输入行"),
    ("ToolbarEntry", "工具栏输入框", "紧凑输入框，适合放在工具栏"),
    ("CompoundEntry", "前后缀输入框", "左右可放单位或图标的输入框"),
    ("PasswordEntry", "密码框", "带显示 / 隐藏切换的密码输入"),
    ("SearchBox", "搜索框", "带放大镜与清空按钮的搜索输入"),
    ("TextArea", "多行文本", "带令牌样式的多行输入区"),
    ("PathField", "路径选择", "路径输入 + 浏览按钮"),
    ("DropZone", "拖放区", "把文件拖进来取路径的区域"),
    # —— 勾选 / 开关 / 单选 ——
    ("Checkbox", "复选框", "自绘勾选框，带勾选动画"),
    ("Check", "单复选框", "没有文字的方形勾选"),
    ("Switch", "开关", "只保留轨道与圆点的开关"),
    ("Radio", "单选按钮", "自绘单选圆点"),
    ("RadioGroup", "单选组", "一组互斥单选，统一读取取值"),
    # —— 分段 / 下拉 ——
    ("Segmented", "分段按钮", "自绘分段选择，选中块带滑动动画"),
    ("SideGroup", "侧边按钮组", "竖排 / 横排互斥按钮，主色细条标记位置"),
    ("SideGroupBar", "按钮组侧边栏", "外层可展开，展开后是按钮组，可直接接 PageSwitcher"),
    ("DropField", "下拉选择", "带弹层的单选下拉"),
    ("TagSelectField", "标签多选", "可搜索的标签多选下拉"),
    ("TreeSelectField", "树形多选", "层级结构的多选下拉"),
    # —— 滑块 / 进度 ——
    ("Slider", "滑块", "带数值显示的自绘滑块"),
    ("RangeSlider", "范围滑块", "双滑块选择一个区间"),
    ("SeekBar", "进度滑条", "可点击定位的进度条"),
    ("ProgressBar", "进度条", "线形进度，支持不确定态"),
    ("Progress", "进度指示", "紧凑的进度指示器"),
    ("RingProgress", "环形进度", "圆环进度，中心可放文字"),
    ("Spinner", "加载转圈", "不确定态的旋转加载指示"),
    ("Stepper", "步进器", "数字增减控件"),
    # —— 日期时间 ——
    ("Calendar", "日历", "月视图日期选择面板"),
    ("DatePicker", "日期选择", "输入框 + 日历弹层"),
    ("TimeField", "时间输入", "时 : 分 的紧凑输入"),
    ("TimePicker", "时间选择", "输入框 + 时间弹层"),
    # —— 数据展示 ——
    ("Card", "卡片", "圆角卡片容器，可带内嵌标题"),
    ("Table", "表格", "固定表头、隔行底色、可滚动"),
    ("CrudTable", "增删改表格", "表格 + 行操作按钮"),
    ("TreeTable", "树形表格", "可展开层级的表格"),
    ("TreeView", "树形视图", "层级树，可展开折叠"),
    ("Timeline", "时间线", "竖向时间轴事件列表"),
    ("Steps", "步骤条", "横向步骤进度"),
    ("Wizard", "向导", "多步表单流程容器"),
    ("Tabs", "标签页", "等宽标签 + 内容区切换"),
    ("Collapsible", "折叠面板", "一行标题 + 向下展开的内容区"),
    ("Accordion", "手风琴", "一组折叠面板，同一时间只展开一个"),
    ("AccordionItem", "手风琴项", "手风琴里的单个面板"),
    ("CodePanel", "代码面板", "等宽字体的代码块"),
    ("Breadcrumb", "面包屑", "层级路径导航"),
    ("Pagination", "分页", "页码条，可前后翻页"),
    ("SidebarNav", "侧边导航", "主框架级侧边栏，页面按需创建"),
    ("Splitter", "分隔面板", "可拖动分隔的两栏容器"),
    ("Scrollable", "可滚动容器", "带样式的滚动区域"),
    ("Frame", "容器", "透明或纯色容器"),
    ("Row", "行容器", "横向排列的网格行"),
    ("ImageViewer", "图片查看", "滚轮缩放、拖动查看大图"),
    ("Skeleton", "骨架屏", "加载中的占位块"),
    ("LoadingOverlay", "加载遮罩", "覆盖父容器并显示加载状态"),
    ("StatusBar", "状态栏", "窗口底部的状态信息条"),
    ("ColorPicker", "颜色选择", "色板 + 输入框取色"),
    ("ColorDialog", "颜色对话框", "弹窗式取色器"),
    ("LazyList", "懒加载列表", "滚动到可视区才创建行"),
    # —— 菜单 / 浮层 / 通知 ——
    ("MenuBar", "菜单栏", "窗口顶部的菜单栏"),
    ("ContextMenu", "右键菜单", "给控件挂右键菜单的底层对象"),
    ("Tooltip", "悬浮提示", "悬停时显示的说明气泡"),
    ("Popover", "浮层", "锚定在控件旁的浮层容器"),
    ("Notifier", "通知器", "窗口顶部 / 底部的浮层提示"),
    ("Dialog", "对话框", "自绘对话框基类"),
    ("Alert", "提示弹窗", "单按钮的提示对话框"),
    ("Confirm", "确认弹窗", "确认 / 取消对话框"),
    ("Prompt", "输入弹窗", "单行输入的对话框"),
    ("ChildWindow", "子窗口", "依附主窗口的子窗口"),
    # —— 图表 ——
    ("LineChart", "折线图", "按数据点连线的趋势图"),
    ("BarChart", "柱状图", "横向或纵向柱状对比"),
    ("PieChart", "饼图", "占比分布"),
    ("RadarChart", "雷达图", "多维度能力对比"),
    ("ScatterChart", "散点图", "两组数值的相关性分布"),
)


def component_catalog() -> dict[str, dict[str, Any]]:
    """取所有组件的目录。

    返回:
        以英文名为键的字典；每个值是
        ``{"name": 英文名, "object": 控件类, "label": 中文名, "description": 说明}``。
        ``object`` 在调用时才解析，``ImageViewer`` 这类懒加载组件也能正常取到。
    """
    import ctk_kit as kit

    return {
        name: {
            "name": name,
            "object": getattr(kit, name),
            "label": label,
            "description": description,
        }
        for name, label, description in _COMPONENTS
    }
