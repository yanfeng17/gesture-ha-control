
import requests
import logging
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class HomeAssistantClient:
    def __init__(self, base_url: str, token: str, verify_ssl: bool = True):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.verify_ssl = verify_ssl
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        # Use a session and disable system proxies to prevent latency/errors
        self.session = requests.Session()
        self.session.trust_env = False

    def check_connection(self) -> bool:
        """Check if connection to HA is valid."""
        try:
            response = self.session.get(
                urljoin(self.base_url, "/api/"),
                headers=self.headers,
                timeout=5,
                verify=self.verify_ssl
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to connect to Home Assistant: {e}")
            return False

    def get_states(self) -> List[Dict[str, Any]]:
        """Get all entity states."""
        try:
            response = self.session.get(
                urljoin(self.base_url, "/api/states"),
                headers=self.headers,
                timeout=10,
                verify=self.verify_ssl
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get states: {e}")
            return []

    def get_services(self) -> List[Dict[str, Any]]:
        """Get all services."""
        try:
            response = self.session.get(
                urljoin(self.base_url, "/api/services"),
                headers=self.headers,
                timeout=10,
                verify=self.verify_ssl
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get services: {e}")
            return []

    def call_service(self, domain: str, service: str, service_data: Dict[str, Any]) -> bool:
        """Call a service."""
        try:
            url = urljoin(self.base_url, f"/api/services/{domain}/{service}")
            logger.info(f"Calling service: {url} with data {service_data}")
            response = self.session.post(
                url,
                headers=self.headers,
                json=service_data,
                timeout=10,
                verify=self.verify_ssl
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to call service {domain}.{service}: {e}")
            return False
