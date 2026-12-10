import ctk_kit as kit
import pprint

catalog = kit.component_catalog()
pprint.pprint(catalog)
print(len(catalog))

# {
#   "name": "Segmented",
#   "object": <class 'ctk_kit.inputs.Segmented'>,
#   "label": "分段按钮",
#   "description": "自绘分段选择，选中块带滑动动画",
# }