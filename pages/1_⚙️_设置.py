
import streamlit as st
import sys
import os

# Add root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.join(current_dir, '..')
sys.path.append(root_dir)

from core.config_manager import config_manager
from core.ha_client import HomeAssistantClient
from core.video_capture import VideoCapture
from core.auth_gate import require_auth

st.set_page_config(page_title="Settings", page_icon="⚙️")
if not require_auth():
    st.stop()
st.title("⚙️ 系统设置")

# HA Configuration
st.header("Home Assistant 连接")
ha_url = st.text_input("Home Assistant URL", value=config_manager.get('ha.url'))
ha_token = st.text_input("长期访问令牌 (Long-Lived Access Token)", value=config_manager.get('ha.token'), type="password")
verify_ssl = st.checkbox(
    "验证 SSL 证书", 
    value=config_manager.get('ha.verify_ssl', True),
    help="如果您使用 HTTPS 且证书是自签名的（或使用 IP 地址访问），请取消选中此项。如果使用 DuckDNS 等公网域名，请保持选中。"
)

if st.button("测试连接"):
    client = HomeAssistantClient(ha_url, ha_token, verify_ssl)
    if client.check_connection():
        st.success("连接成功！")
        # Update config
        config_manager.set('ha.url', ha_url)
        config_manager.set('ha.token', ha_token)
        config_manager.set('ha.verify_ssl', verify_ssl)
        # Update session state
        st.session_state.ha_client = client
    else:
        st.error("连接失败，请检查 URL 和 Token")

# Camera Configuration
st.header("摄像头配置")
cam_source = st.text_input("摄像头源 (0 代表本地 USB, 或输入 RTSP URL)", value=str(config_manager.get('camera.source', 0)))

if st.button("更新摄像头"):
    config_manager.set('camera.source', cam_source)
    # Re-init capture
    if 'video_cap' in st.session_state:
        st.session_state.video_cap.release()
        st.session_state.video_cap = VideoCapture(cam_source)
    st.success("摄像头配置已更新")

# Gesture Parameters
st.header("识别参数")
conf_thresh = st.slider("置信度阈值", 0.1, 1.0, float(config_manager.get('gesture.confidence_threshold', 0.5)))
min_det = st.slider("最小连续检测次数", 1, 10, int(config_manager.get('gesture.min_detections', 2)))
cooldown = st.slider("触发冷却时间 (秒)", 0.5, 5.0, float(config_manager.get('gesture.cooldown', 1.5)))

if st.button("保存参数"):
    config_manager.set('gesture.confidence_threshold', conf_thresh)
    config_manager.set('gesture.min_detections', min_det)
    config_manager.set('gesture.cooldown', cooldown)
    
    # 通知后台服务重载参数
    try:
        import requests
        requests.get("http://localhost:5000/reload_params", timeout=2)
        st.success(f"参数已保存并应用（冷却时间: {cooldown}秒）")
    except:
        st.warning("参数已保存，但未能通知后台服务。请重启应用生效。")


