
import cv2
import time
import logging
from typing import Union, Tuple, Optional
import numpy as np

logger = logging.getLogger(__name__)

class VideoCapture:
    def __init__(self, source: Union[int, str] = 0):
        self.source = source
        self.cap = None
        self._last_frame = None
        
    def start(self):
        """Start video capture."""
        if self.cap is not None:
            return

        logger.info(f"Opening video source: {self.source}")
        # If source is digit string, convert to int
        if isinstance(self.source, str) and self.source.isdigit():
            self.source = int(self.source)
            
        self.cap = cv2.VideoCapture(self.source)
        
        if not self.cap.isOpened():
            logger.error(f"Failed to open video source: {self.source}")
            raise RuntimeError(f"Could not open video source {self.source}")
        
        # Optimize for low latency
        logger.info("Applying low-latency optimizations")
        
        # Set minimal buffer size (reduces latency significantly)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # For RTSP streams, apply additional optimizations
        if isinstance(self.source, str) and 'rtsp' in str(self.source).lower():
            logger.info("Detected RTSP stream, applying RTSP-specific optimizations")
            # Use H264 codec for better performance
            try:
                self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('H','2','6','4'))
            except:
                pass  # Ignore if not supported
            
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Read a frame with aggressive frame dropping to minimize latency."""
        if self.cap is None or not self.cap.isOpened():
            self.start() # Try to auto-reconnect
            
        if self.cap is None or not self.cap.isOpened():
            return False, None
        
        try:
            # CRITICAL: Aggressively drop buffered frames to get latest frame
            # This is the key to reducing RTSP latency!
            # Reference: shoushi-HA project
            for _ in range(5):  # Drop 5 old buffered frames
                self.cap.grab()  # Fast frame grab without decoding
            
            # Now read the latest frame
            ret, frame = self.cap.read()
            if ret:
                self._last_frame = frame
            else:
                logger.warning("Failed to read frame")
                
            return ret, frame
        except Exception as e:
            logger.error(f"Error reading frame: {e}")
            return False, None

    def release(self):
        """Release resources."""
        if self.cap:
            self.cap.release()
            self.cap = None
            
    def is_opened(self) -> bool:
        return self.cap is not None and self.cap.isOpened()
