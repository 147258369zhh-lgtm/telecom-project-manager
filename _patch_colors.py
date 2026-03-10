"""一次性执行的颜色 token 替换脚本"""
content = open(r'c:\Users\29136\2.28\app\ui\fluent_styles.py', encoding='utf-8').read()

start = content.find('LIGHT = {')
end = content.find('\nDARK = {', start)

new_block = (
    'LIGHT = {\n'
    '    # 背景层 -- 微蓝调冷灰，消除白纸感，建立层次\n'
    '    "bg_mica":        "#eef1f8",   # 底层冷蓝灰底影\n'
    '    "bg_base":        "#f6f8fd",   # 侧边导航区极淡蓝白\n'
    '    "bg_card":        "#ffffff",   # 内容卡片纯白\n'
    '    "bg_card_alt":    "#f3f6fb",   # 表格交错行\n'
    '    "bg_overlay":     "rgba(255,255,255,0.96)",\n'
    '\n'
    '    # 边框 -- 加强层次，消除平淡\n'
    '    "border_subtle":  "#dce5f0",\n'
    '    "border":         "#b8c9dc",\n'
    '    "border_strong":  "#8aa3bc",\n'
    '\n'
    '    # 强调色 -- 低饱和科技蓝（莫兰迪调）\n'
    '    "accent":         "#4080c8",\n'
    '    "accent_hover":   "#3370b8",\n'
    '    "accent_pressed": "#285fa0",\n'
    '    "accent_light":   "#d8e8f6",\n'
    '    "accent_text":    "#1a4a80",\n'
    '\n'
    '    # 文字 -- 偏蓝调深色\n'
    '    "text_primary":   "#1c2b40",\n'
    '    "text_secondary": "#3d5270",\n'
    '    "text_tertiary":  "#7a90a8",\n'
    '    "text_link":      "#4080c8",\n'
    '    "text_on_accent": "#ffffff",\n'
    '\n'
    '    # 交互状态\n'
    '    "hover_bg":       "rgba(64,128,200,0.06)",\n'
    '    "pressed_bg":     "rgba(64,128,200,0.12)",\n'
    '    "sel_bg":         "rgba(64,128,200,0.09)",\n'
    '    "sel_border":     "#4080c8",\n'
    '\n'
    '    # 功能色 -- 清淡莫兰迪\n'
    '    "success":        "#2d7a56",\n'
    '    "success_bg":     "#e3f4ec",\n'
    '    "warning":        "#856300",\n'
    '    "warning_bg":     "#fdf4d8",\n'
    '    "danger":         "#9b3535",\n'
    '    "danger_bg":      "#fbe8e8",\n'
    '    "info":           "#3369a8",\n'
    '    "info_bg":        "#dce9f6",\n'
    '\n'
    '    # 阴影\n'
    '    "shadow_sm":      "rgba(20,40,80,0.07)",\n'
    '    "shadow_md":      "rgba(20,40,80,0.13)",\n'
    '}\n\n'
)

content = content[:start] + new_block + content[end:]
open(r'c:\Users\29136\2.28\app\ui\fluent_styles.py', 'w', encoding='utf-8').write(content)
print('fluent_styles.py LIGHT token 替换成功')
