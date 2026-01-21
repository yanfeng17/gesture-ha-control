import yaml
import os
import threading
import logging

logger = logging.getLogger(__name__)

class ConfigManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, config_path="config.yaml"):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ConfigManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, config_path="config.yaml"):
        if self._initialized:
            return
            
        self.config_path = config_path
        self.config = {}
        self.load_config()
        self._initialized = True

    def load_config(self):
        """Load configuration from YAML file."""
        if not os.path.exists(self.config_path):
            logger.warning(f"Config file not found: {self.config_path}, using defaults")
            self.config = {}
            return

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f) or {}
            logger.info("Configuration loaded successfully")
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            self.config = {}

    def save_config(self):
        """Save current configuration to YAML file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
            logger.info("Configuration saved successfully")
        except Exception as e:
            logger.error(f"Error saving config: {e}")

    def get(self, key, default=None):
        """Get a configuration value using dot notation (e.g., 'ha.url').
        
        Environment variables take precedence over config file values.
        Supported env vars:
        - HA_URL: Home Assistant URL (maps to ha.url)
        - HA_TOKEN: Home Assistant token (maps to ha.token)
        - CAMERA_SOURCE: Camera source (maps to camera.source)
        """
        # 1. Try config file first (User settings override Environment defaults)
        keys = key.split('.')
        value = self.config
        found_in_config = True
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                found_in_config = False
                break
        
        if found_in_config and value is not None:
            return value

        # 2. Check environment variables
        env_mapping = {
            'ha.url': 'HA_URL',
            'ha.token': 'HA_TOKEN',
            'camera.source': 'CAMERA_SOURCE',
        }
        
        env_var = env_mapping.get(key)
        if env_var and os.getenv(env_var):
            env_value = os.getenv(env_var)
            # Try to convert to int for camera.source
            if key == 'camera.source':
                try:
                    return int(env_value)
                except ValueError:
                    return env_value
            return env_value

        return default

    def set(self, key, value):
        """Set a configuration value using dot notation."""
        keys = key.split('.')
        target = self.config
        for k in keys[:-1]:
            target = target.setdefault(k, {})
        target[keys[-1]] = value
        self.save_config()

# Global instance
config_manager = ConfigManager()
