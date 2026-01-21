# HA服务描述中英文映射
SERVICE_DESC_CN = {
    # Light
    "Turn on one or more lights.": "打开一个或多个灯。",
    "Turn off one or more lights.": "关闭一个或多个灯。",
    "Toggle one or more lights.": "切换一个或多个灯的状态。",
    "Toggles one or more lights, from on to off, or, off to on, based on their current state.": "切换一个或多个灯的状态（开关互换）。",
    "Toggles a light.": "切换灯的状态。",
    "Turns on a light.": "打开灯。",
    "Turns off a light.": "关闭灯。",
    
    # Switch
    "Turn on a switch.": "打开开关。",
    "Turn off a switch.": "关闭开关。",
    "Toggle a switch.": "切换开关状态。",
    "Turns on a switch.": "打开开关。",
    "Turns off a switch.": "关闭开关。",
    "Toggles a switch.": "切换开关状态。",
    
    # Media Player
    "Turn on media player.": "打开媒体播放器。",
    "Turn off media player.": "关闭媒体播放器。",
    "Toggle media player.": "切换媒体播放器状态。",
    "Send the media player the command to pause.": "暂停媒体播放器。",
    "Send the media player the command for play.": "播放媒体。",
    "Send the media player the command for next track.": "播放下一首。",
    "Send the media player the command for previous track.": "播放上一首。",
    
    # Cover
    "Open a cover.": "打开窗帘/覆盖物。",
    "Close a cover.": "关闭窗帘/覆盖物。",
    "Toggle a cover open/closed.": "切换窗帘状态。",
    "Stop a cover.": "停止窗帘。",
    
    # Climate
    "Turn on climate device.": "打开空调/温控设备。",
    "Turn off climate device.": "关闭空调/温控设备。",
    "Set target temperature.": "设置目标温度。",
    
    # Automation
    "Trigger an automation.": "触发自动化。",
    "Turn on an automation.": "启用自动化。",
    "Turn off an automation.": "禁用自动化。",
    "Toggle an automation.": "切换自动化状态。",
    "Reload the automation configuration.": "重新加载自动化配置。",
    "Reloads the automation configuration.": "重新加载自动化配置。",
    
    # Script
    "Run a script.": "运行脚本。",
    "Turn on a script.": "启动脚本。",
    "Turn off a script.": "停止脚本。",
    "Toggle a script.": "切换脚本状态。",
    "Reload scripts from the configuration.": "从配置重新加载脚本。",
    
    # Scene
    "Activate a scene.": "激活场景。",
    "Turn on a scene.": "激活场景。",
    "Reload scenes from the configuration.": "从配置重新加载场景。",
    
    # Generic
    "Reload the configuration.": "重新加载配置。",
    "Restart the system.": "重启系统。",
    "Stop the system.": "停止系统。",
}

def translate_service_desc(en_desc: str) -> str:
    """
    将英文服务描述翻译为中文
    如果没有对应翻译，返回原文
    """
    # 精确匹配
    if en_desc in SERVICE_DESC_CN:
        return SERVICE_DESC_CN[en_desc]
    
    # 模糊匹配（去除句号等）
    clean_desc = en_desc.strip().rstrip('.')
    for en, cn in SERVICE_DESC_CN.items():
        if clean_desc.lower() == en.strip().rstrip('.').lower():
            return cn
    
    # 未找到翻译，返回原文
    return en_desc
