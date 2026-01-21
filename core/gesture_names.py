# 手势名称中英文映射
GESTURE_NAMES_CN = {
    'CLOSED_FIST': '握拳',
    'OPEN_PALM': '张开手掌',
    'POINTING_UP': '食指向上',
    'THUMBS_DOWN': '点踩',
    'THUMBS_UP': '点赞',
    'PEACE': '剪刀手',
    'I_LOVE_YOU': '我爱你',
    'OK_SIGN': 'OK手势',
    'NONE': '无手势'
}

GESTURE_NAMES_EN = {
    '握拳': 'CLOSED_FIST',
    '张开手掌': 'OPEN_PALM',
    '食指向上': 'POINTING_UP',
    '点踩': 'THUMBS_DOWN',
    '点赞': 'THUMBS_UP',
    '剪刀手': 'PEACE',
    '我爱你': 'I_LOVE_YOU',
    'OK手势': 'OK_SIGN',
    '无手势': 'NONE'
}

def get_cn_name(en_name: str) -> str:
    """将英文手势名转换为中文"""
    return GESTURE_NAMES_CN.get(en_name, en_name)

def get_en_name(cn_name: str) -> str:
    """将中文手势名转换为英文"""
    return GESTURE_NAMES_EN.get(cn_name, cn_name)
