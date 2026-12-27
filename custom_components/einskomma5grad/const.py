"""Constants for the 1KOMMA5GRAD integration."""

from datetime import timedelta
from enum import StrEnum

DEFAULT_SCAN_INTERVAL = 60

CONF_ERROR_REPORTING = "error_reporting"

# Callback URL the browser is redirected to after the 1KOMMA5° login, pasted by the user
CONF_CALLBACK_URL = "callback_url"
# Chrome extension that shows the login callback address (browser-extension/).
LOGIN_HELPER_URL = "https://chromewebstore.google.com/detail/bkgjchegebmlicaaneojbcbjbobalafg"
DEFAULT_ERROR_REPORTING = False

# Minimum and maximum allowed scan interval (seconds)
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 3600

# Market prices are rate limited (1 request/minute) and change slowly
PRICE_REFRESH_INTERVAL = timedelta(minutes=15)

# Savings, Heartbeat price and Energy Trader figures only move slowly
INSIGHTS_REFRESH_INTERVAL = timedelta(hours=1)

# Heartbeat AI decisions are planned day-ahead and change rarely
OPTIMIZATION_REFRESH_INTERVAL = timedelta(minutes=15)

# Range of optimization windows fetched around now
OPTIMIZATION_LOOKBEHIND = timedelta(hours=12)
OPTIMIZATION_LOOKAHEAD = timedelta(hours=36)

# Window of the savings figure, in days
SAVINGS_WINDOW_DAYS = 30

DOMAIN = "einskomma5grad"

CURRENCY_ICON = "mdi:cash"


class DeviceType(StrEnum):
    """Device types for mapping entities to HA device registry entries."""

    GATEWAY = "gateway"
    HYBRID = "hybrid"
    BATTERY = "battery"
    EV_CHARGER = "ev_charger"
    HEAT_PUMP = "heat_pump"
