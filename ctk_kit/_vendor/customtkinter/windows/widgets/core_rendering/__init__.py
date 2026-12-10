from .ctk_canvas import CTkCanvas
from .draw_engine import DrawEngine

CTkCanvas.init_font_character_mapping()

# 回退到官方的 font_shapes 绘制：图片圆角方案会让部分"透明底"控件（展开标题栏、
# 右键菜单区域、多行文本）填成纯黑，且启动要多渲染几百张图。先恢复官方画法。
DrawEngine.preferred_drawing_method = "font_shapes"
