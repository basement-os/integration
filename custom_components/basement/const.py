"""Constants of the Basement OS integration."""

from datetime import timedelta

DOMAIN = "basement"
DEFAULT_PORT = 8125
SCAN_INTERVAL = timedelta(seconds=20)
CONF_AGENT_ID = "agent_id"
CONF_USER_ID = "user_id"
BOOTSTRAP_FILE = "bootstrap.json"
INGRESS_COOKIE = "basement_ingress"
INGRESS_PATH = "/api/basement_ingress"
PANEL_URL = "basement"
