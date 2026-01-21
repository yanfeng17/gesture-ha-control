
import time
import json
import logging
import os
from collections import deque
from typing import Dict, List, Optional
from core.config_manager import config_manager
from core.ha_client import HomeAssistantClient

logger = logging.getLogger(__name__)

class GestureBuffer:
    """Handles gesture debouncing, stability check, and cooldown."""
    
    def __init__(self, min_detections=None, cooldown=None):
        self.min_detections = min_detections or config_manager.get('gesture.min_detections', 2)
        self.cooldown = cooldown or config_manager.get('gesture.cooldown', 1.5)
        
        # Buffer for recent detections: deque of (gesture_name, detection_time)
        self.history = deque(maxlen=config_manager.get('gesture.min_detections', 2) + 2)
        
        self.last_triggered_time = 0.0
        self.last_triggered_gesture = "NONE"

    def add_detection(self, gesture: Optional[str], confidence: float) -> Optional[str]:
        """
        Add detection to buffer and return gesture if it should trigger.
        Returns None if no trigger action is needed.
        """
        current_time = time.time()
        
        if gesture is None or gesture == "NONE":
            self.history.clear()
            return None
            
        self.history.append((gesture, current_time))
        
        # Check stability
        if self._is_stable(gesture) and self._can_trigger(current_time):
            self.last_triggered_time = current_time
            self.last_triggered_gesture = gesture
            self.history.clear() # Clear buffer after trigger to prevent double fire
            return gesture
            
        return None

    def _is_stable(self, gesture: str) -> bool:
        """Check if gesture appears consecutively enough times."""
        if len(self.history) < self.min_detections:
            return False
            
        # Check the last N detections
        # Note: self.history contains tuples (gesture, time)
        # We need to check if the last 'min_detections' entries match the current gesture
        count = 0
        for g, t in list(self.history)[-self.min_detections:]:
            if g == gesture:
                count += 1
        
        return count >= self.min_detections

    def _can_trigger(self, current_time: float) -> bool:
        """Check cooldown."""
        return (current_time - self.last_triggered_time) > self.cooldown


class ActionDispatcher:
    def __init__(self, ha_client: HomeAssistantClient):
        self.ha_client = ha_client
        self.mappings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'gesture_mappings.json')
        self.mappings = []
        self.load_mappings()
        self.gesture_buffer = GestureBuffer()

    def load_mappings(self):
        """Load mappings from JSON."""
        if not os.path.exists(self.mappings_path):
            logger.warning(f"Mappings file not found: {self.mappings_path}")
            self.mappings = []
            return

        try:
            with open(self.mappings_path, 'r', encoding='utf-8') as f:
                self.mappings = json.load(f)
            logger.info(f"Loaded {len(self.mappings)} gesture mappings")
        except Exception as e:
            logger.error(f"Error loading mappings: {e}")
            self.mappings = []

    def save_mappings(self):
        """Save mappings to JSON."""
        try:
            with open(self.mappings_path, 'w', encoding='utf-8') as f:
                json.dump(self.mappings, f, indent=2, ensure_ascii=False)
            logger.info("Mappings saved")
        except Exception as e:
            logger.error(f"Error saving mappings: {e}")

    def process_gesture(self, gesture: str, confidence: float):
        """Process detected gesture and trigger actions."""
        
        # Debounce logic
        trigger_gesture = self.gesture_buffer.add_detection(gesture, confidence)
        
        if trigger_gesture:
            logger.info(f"Gesture TRIGGERED: {trigger_gesture}")
            self._execute_action(trigger_gesture)
            return trigger_gesture  # Tell caller it triggered
        return None

    def _execute_action(self, gesture: str):
        """Execute HA action for the gesture asynchronously."""
        import threading
        
        def run_action():
            for mapping in self.mappings:
                if mapping.get('gesture') == gesture:
                    action = mapping.get('action', {})
                    domain = action.get('domain')
                    service = action.get('service')
                    entity_id = action.get('entity_id')
                    
                    if domain and service and entity_id:
                        logger.info(f"Executing action for {gesture}: {domain}.{service} -> {entity_id}")
                        
                        # HA REST API format (flat structure)
                        # Note: The YAML format user showed is for automation config, not REST API
                        payload = {
                            "entity_id": entity_id
                        }
                        
                        success = self.ha_client.call_service(
                            domain, service, payload
                        )
                        if success:
                            logger.info("Action executed successfully")
                        else:
                            logger.error("Action execution failed")

        # Run in background thread to avoid blocking video stream
        threading.Thread(target=run_action, daemon=True).start()

