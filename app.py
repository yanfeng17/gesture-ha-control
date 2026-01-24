
import streamlit as st
import time
import requests
import subprocess
import sys
import os
import atexit

# Add to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.gesture_names import get_cn_name
from core.auth_gate import require_auth

st.set_page_config(
    page_title="Gesture HA Control",
    page_icon="🖐️",
    layout="wide",
    initial_sidebar_state="expanded",
)

if not require_auth():
    st.stop()

st.title("🖐️ 手势控制仪表盘")

# Start Flask Server in Background if not running
def start_server():
    if 'server_process' not in st.session_state:
        # Check if port 5000 is open (with retries)
        server_ready = False
        try:
            requests.get("http://localhost:5000/status", timeout=1)
            server_ready = True
        except:
            pass
            
        if not server_ready:
            # Start process
            cmd = [sys.executable, "server.py"]
            # Redirect output to file to avoid console spam/blocking if needed, but for now specific pipe
            proc = subprocess.Popen(cmd)
            st.session_state.server_process = proc
            
            # Wait for server to start
            with st.spinner("正在启动后台服务，请稍候..."):
                for i in range(10):
                    try:
                        requests.get("http://localhost:5000/status", timeout=2)
                        server_ready = True
                        break
                    except:
                        time.sleep(1)
            
            if server_ready:
                st.session_state.server_running = True
                st.success("后台服务启动成功！")
            else:
                st.error("后台服务启动超时，请检查日志。")
        else:
            st.session_state.server_running = True

start_server()

# Sidebar
st.sidebar.header("状态监控")

# Polling status from Flask
try:
    status_res = requests.get("http://localhost:5000/status", timeout=3.0)
    if status_res.status_code == 200:
        status_data = status_res.json()
        st.sidebar.success("后台服务运行中")
        
        server_gesture = status_data.get('gesture', 'NONE')
        server_conf = status_data.get('confidence', 0.0)
        server_logs = status_data.get('logs', [])
        
        # 转换为中文
        cn_gesture = get_cn_name(server_gesture)
    else:
        st.sidebar.error("后台服务响应错误")
        cn_gesture = "错误"
        server_conf = 0.0
        server_logs = []
except:
    st.sidebar.error("无法连接后台服务")
    cn_gesture = "未连接"
    server_conf = 0.0
    server_logs = []

st.sidebar.markdown("---")
# Control embedded in Streamlit is tricky for separate process
# We just rely on the server running

# Main Interface - MJPEG Video Stream via iframe
st.subheader("实时预览")

# Use Streamlit's components.html to embed video feed in iframe
import streamlit.components.v1 as components

# Get the current page's hostname from browser (using query params)
# We'll pass it to the iframe via URL parameters
video_html = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{
            margin: 0;
            padding: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #1a1a1a;
            min-height: 400px;
        }}
        #video-container {{
            width: 100%;
            max-width: 100%;
            display: flex;
            justify-content: center;
        }}
        #video-stream {{
            max-width: 100%;
            height: auto;
            border-radius: 10px;
            border: 2px solid #333;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        }}
        #error-msg {{
            color: #ff4444;
            text-align: center;
            padding: 20px;
            background: #ffe6e6;
            border-radius: 10px;
            margin: 20px;
        }}
        #debug-info {{
            color: #888;
            font-size: 12px;
            text-align: center;
            margin-top: 10px;
        }}
    </style>
</head>
<body>
    <div id="video-container">
        <img id="video-stream" alt="Loading video stream...">
        <div id="error-msg" style="display:none;">
            <h3>⚠️ 视频流加载失败</h3>
            <p>请检查摄像头连接和后台服务状态</p>
            <button onclick="location.reload()" style="padding: 10px 20px; background: #4CAF50; color: white; border: none; border-radius: 5px; cursor: pointer;">
                🔄 重新加载
            </button>
            <div id="debug-info"></div>
        </div>
    </div>
    <script>
        // Extract hostname from URL parameters or try to get from parent/window
        var urlParams = new URLSearchParams(window.location.search);
        var hostname = urlParams.get('hostname');
        var protocol = urlParams.get('protocol') || 'http:';
        
        // Fallback: try to get from window/parent
        if (!hostname) {{
            try {{
                // Try parent window first (if not blocked by CORS)
                if (window.parent && window.parent !== window && window.parent.location) {{
                    hostname = window.parent.location.hostname;
                    protocol = window.parent.location.protocol;
                }}
            }} catch (e) {{
                console.log('Cannot access parent location:', e);
            }}
            
            // Fallback to current window
            if (!hostname) {{
                hostname = window.location.hostname || 'localhost';
            }}
        }}
        
        // Add timestamp to prevent browser caching
        var timestamp = new Date().getTime();
        var videoUrl = protocol + '//' + hostname + ':18500/video_feed?t=' + timestamp;
        
        var videoElement = document.getElementById('video-stream');
        var errorMsg = document.getElementById('error-msg');
        var debugInfo = document.getElementById('debug-info');
        
        videoElement.onerror = function() {{
            console.error('Video stream failed to load');
            console.error('Attempted URL:', videoUrl);
            videoElement.style.display = 'none';
            errorMsg.style.display = 'block';
            debugInfo.textContent = 'URL: ' + videoUrl;
        }};
        
        videoElement.onload = function() {{
            console.log('Video stream loaded from:', videoUrl);
            videoElement.style.display = 'block';
            errorMsg.style.display = 'none';
        }};
        
        // Set source
        videoElement.src = videoUrl;
        console.log('Attempting to load video from:', videoUrl);
        console.log('Hostname:', hostname, 'Protocol:', protocol);
    </script>
</body>
</html>
"""

# Render the HTML in an iframe (Streamlit will inject the parent URL info)
# Increased height to show full video
components.html(video_html, height=800, scrolling=False)
