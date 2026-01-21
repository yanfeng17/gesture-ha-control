
from flask import Flask, Response, jsonify
import cv2
import threading
import time
import logging
from core.video_capture import VideoCapture
from core.gesture_engine import GestureEngine
from core.action_dispatcher import ActionDispatcher
from core.config_manager import config_manager
from core.ha_client import HomeAssistantClient
from core.gesture_names import get_cn_name

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

class VideoStreamer:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(VideoStreamer, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.camera = None
        self.gesture_engine = None
        self.dispatcher = None
        self.ha_client = None
        
        self.output_frame = None
        self.lock = threading.Lock()
        self.is_running = False
        self.thread = None
        
        # Shared state for UI
        self.current_gesture = "NONE"
        self.current_confidence = 0.0
        self.recent_logs = []
        
        self._initialized = True

    def start(self):
        if self.is_running:
            return
            
        # Initialize components
        source = config_manager.get('camera.source', 0)
        self.camera = VideoCapture(source)
        self.camera.start()
        
        self.gesture_engine = GestureEngine()
        
        # HA Client & Dispatcher
        token = config_manager.get('ha.token', '')
        url = config_manager.get('ha.url', 'http://homeassistant.local:8123')
        self.ha_client = HomeAssistantClient(url, token)
        self.dispatcher = ActionDispatcher(self.ha_client)
        
        self.is_running = True
        self.thread = threading.Thread(target=self.process_loop, daemon=True)
        self.thread.start()
        logger.info("Video Streamer started")

    def stop(self):
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=2)
            
        if self.camera:
            self.camera.release()
            
        if self.gesture_engine:
            self.gesture_engine.release()
            
        logger.info("Video Streamer stopped")

    def process_loop(self):
        while self.is_running:
            if not self.camera.is_opened():
                time.sleep(1)
                continue
            
            ret, frame = self.camera.read()
            if not ret:
                continue

            # Flip for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Gesture Recognition
            gesture, confidence = self.gesture_engine.process_frame(frame)
            
            # Dispatch Action
            triggered = self.dispatcher.process_gesture(gesture, confidence)
            
            # Update Shared State
            with self.lock:
                # 更新当前检测到的手势（即使未触发）
                self.current_gesture = gesture if gesture else "NONE"
                self.current_confidence = confidence
                
                # 记录触发的动作
                if triggered:
                    cn_name = get_cn_name(triggered)
                    log_entry = f"{time.strftime('%H:%M:%S')} 触发: {cn_name}"
                    self.recent_logs.append(log_entry)
                    if len(self.recent_logs) > 15:
                        self.recent_logs.pop(0)
                
                # Draw Overlay
                if gesture and gesture != 'NONE':
                    from PIL import Image, ImageDraw, ImageFont
                    import numpy as np
                    
                    # Convert to PIL
                    pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    draw = ImageDraw.Draw(pil_img)
                    
                    # 尝试使用中文字体 - 增大字体到192（占画面约2/3宽度）
                    font = None
                    font_paths = [
                        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",  # Docker容器中的字体
                        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # 备选英文字体
                        "msyh.ttc",  # Windows微软雅黑
                        "simhei.ttf",  # Windows黑体
                    ]
                    
                    for font_path in font_paths:
                        try:
                            font = ImageFont.truetype(font_path, 192)  # 从96增大到192
                            break
                        except:
                            continue
                    
                    if font is None:
                        # 最后使用默认字体
                        try:
                            font = ImageFont.load_default()
                        except:
                            font = None
                    
                    cn_gesture = get_cn_name(gesture)
                    text = f"{cn_gesture} {confidence:.2f}"
                    color = (0, 255, 0) if triggered else (255, 165, 0)  # RGB
                    
                    # 绘制文字
                    if font:
                        draw.text((10, 10), text, font=font, fill=color)
                    else:
                        # 如果字体加载失败，使用OpenCV绘制（但可能无法显示中文）
                        cv2.putText(frame, text, (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 
                                    5.0, (0, 255, 0) if triggered else (255, 165, 0), 10)
                        continue_with_pil = False
                    
                    # Convert back to OpenCV only if we used PIL
                    if font:
                        frame = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                
                # Resize
                h, w = frame.shape[:2]
                if w > 640:
                    frame = cv2.resize(frame, (640, 360), interpolation=cv2.INTER_LINEAR)
                
                # Encode
                ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 40])
                if ret:
                    self.output_frame = buffer.tobytes()
            
            # Limit loop FPS roughly (processing time excluded)
            time.sleep(0.01) 

    def reload_mappings(self):
        """重载手势映射配置"""
        with self.lock:
            if self.dispatcher:
                self.dispatcher.load_mappings()
                logger.info("Mappings reloaded")
    
    def reload_gesture_params(self):
        """重载手势识别参数（需要重新初始化buffer）"""
        with self.lock:
            if self.dispatcher:
                # 重新创建GestureBuffer以应用新参数
                from core.action_dispatcher import GestureBuffer
                self.dispatcher.gesture_buffer = GestureBuffer()
                logger.info(f"Gesture params reloaded: cooldown={self.dispatcher.gesture_buffer.cooldown}s")

streamer = VideoStreamer()

@app.route('/video_feed')
def video_feed():
    """Stream video frames as MJPEG with low latency"""
    def generate():
        retry_count = 0
        max_retries = 100
        
        while True:
            with streamer.lock:
                if streamer.output_frame is None:
                    retry_count += 1
                    if retry_count > max_retries:
                        yield (b'--frame\r\n'
                               b'Content-Type: text/plain\r\n\r\n' + 
                               b'Camera not ready\r\n')
                        break
                    time.sleep(0.1)
                    continue
                    
                frame_data = streamer.output_frame
                retry_count = 0
            
            try:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
            except GeneratorExit:
                print("[video_feed] Client disconnected")
                break
            except Exception as e:
                print(f"[video_feed] Error streaming frame: {e}")
                break
            
            # Stream rate
            time.sleep(0.05)
    
    response = Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')
    
    # Aggressive anti-caching headers to prevent browser buffering
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET'
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    # Force immediate delivery without buffering
    response.headers['X-Accel-Buffering'] = 'no'
    # Close connection after stream to prevent keepalive buffering
    response.headers['Connection'] = 'close'
    
    return response

@app.route('/status')
def status():
    """Get current gesture recognition status"""
    with streamer.lock:
        status_data = {
            "gesture": streamer.current_gesture,
            "confidence": streamer.current_confidence,
            "logs": list(reversed(streamer.recent_logs))
        }
    
    response = jsonify(status_data)
    # Add CORS headers
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response

@app.route('/reload_config')
def reload_config():
    """重载手势映射配置"""
    streamer.reload_mappings()
    return {"status": "ok", "message": "Gesture mappings reloaded"}

@app.route('/reload_params')
def reload_params():
    """重载手势识别参数（冷却时间等）"""
    streamer.reload_gesture_params()
    return {"status": "ok", "message": "Gesture parameters reloaded"}


if __name__ == '__main__':
    # Auto-start streamer for standalone test
    streamer.start()
    app.run(host='0.0.0.0', port=5000, threaded=True, debug=False)
