
import os
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from typing import Optional, Tuple, Dict
import logging
from core.config_manager import config_manager

# CRITICAL: Disable GPU BEFORE importing mediapipe if needed, 
# but usually for CPU inference it's fine. 
# os.environ['MEDIAPIPE_DISABLE_GPU'] = '1'

logger = logging.getLogger(__name__)

class GestureEngine:
    """
    MediaPipe Gesture Recognizer wrapper.
    Uses Google's pre-trained model for 7 built-in gestures + Custom OK gesture.
    """
    
    def __init__(self):
        # Gesture mapping: Google name -> Our name
        self.GESTURE_MAPPING = {
            'Closed_Fist': 'CLOSED_FIST',
            'Open_Palm': 'OPEN_PALM',
            'Pointing_Up': 'POINTING_UP',
            'Thumb_Down': 'THUMBS_DOWN',
            'Thumb_Up': 'THUMBS_UP',
            'Victory': 'PEACE',
            'ILoveYou': 'I_LOVE_YOU',
            'None': 'NONE',
            'Unknown': 'NONE'
        }
        
        # Human readable names
        self.GESTURE_NAMES = {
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
        
        # Initialize GestureRecognizer
        # Model path relative to this file: ../models/gesture_recognizer.task
        current_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(current_dir, '..', 'models', 'gesture_recognizer.task')
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.GestureRecognizerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.recognizer = vision.GestureRecognizer.create_from_options(options)
        logger.info("Gesture Engine initialized")

    def get_enabled_gestures(self) -> Dict[str, bool]:
        """Get enabled gestures from config."""
        return config_manager.get('gesture.enabled_gestures', {})

    def process_frame(self, frame: np.ndarray) -> Tuple[Optional[str], float]:
        """
        Process a single frame and detect hand gesture.
        """
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            
            # Recognize
            results = self.recognizer.recognize(mp_image)
            
            if not results.gestures:
                return None, 0.0
            
            # Get first hand gesture
            gesture = results.gestures[0][0]
            google_name = gesture.category_name
            confidence = gesture.score
            
            our_name = self.GESTURE_MAPPING.get(google_name, 'NONE')
            
            # Custom OK Sign detection
            if our_name == 'NONE' and results.hand_landmarks:
                if self._is_ok_sign(results.hand_landmarks[0]):
                    our_name = 'OK_SIGN'
                    confidence = 0.85 # Artificial confidence
            
            # Check if enabled
            enabled_gestures = self.get_enabled_gestures()
            if our_name != 'NONE' and not enabled_gestures.get(our_name, True):
                return 'NONE', confidence
                
            return our_name, confidence
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return None, 0.0

    def _is_ok_sign(self, landmarks) -> bool:
        """Custom OK sign detection algorithm."""
        # 4=Thumb Tip, 8=Index Tip
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        
        # Distance check (normalized coordinates)
        dist = np.sqrt((thumb_tip.x - index_tip.x)**2 + 
                       (thumb_tip.y - index_tip.y)**2 + 
                       (thumb_tip.z - index_tip.z)**2)
                       
        if dist > 0.05: return False
        
        # Check other fingers extended
        # Middle(12) < MiddlePip(10) (y increases downwards)
        middle_extended = landmarks[12].y < landmarks[10].y
        ring_extended = landmarks[16].y < landmarks[14].y
        pinky_extended = landmarks[20].y < landmarks[18].y
        
        return middle_extended and ring_extended and pinky_extended

    def release(self):
        if self.recognizer:
            self.recognizer.close()
