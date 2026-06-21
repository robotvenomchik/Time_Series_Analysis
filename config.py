"""
Configuration for Kyiv Air Raid Alert Analysis
Data source: kyiv.digital (HTML scraping, no API key needed)
"""

from pathlib import Path

# ============================================================================
# PATHS
# ============================================================================
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"

for directory in [DATA_DIR, MODELS_DIR, LOGS_DIR]:
    directory.mkdir(exist_ok=True)

# ============================================================================
# DATABASE
# ============================================================================
DATABASE_PATH = DATA_DIR / "alerts.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# ============================================================================
# DATA SOURCES — public websites, no API key required
# ============================================================================
# Primary: Full Kyiv alert history table (HTML scraping)
KYIV_STATS_URL = "https://kyiv.digital/storage/air-alert/stats.html"

# Secondary: air-alarms.in.ua region page (HTML scraping)
AIR_ALARMS_KYIV_URL = "https://air-alarms.in.ua/region/kyiv"

# ============================================================================
# REGIONS — Kyiv focused
# ============================================================================
REGIONS = ["Kyiv"]

# Kyiv coordinates
KYIV_LAT = 50.4501
KYIV_LON = 30.5234

# ============================================================================
# TIME SERIES PARAMETERS
# ============================================================================
AGGREGATION_FREQ = "D"   # Daily aggregation
HISTORICAL_DAYS = 1500   # Go all the way back (since Feb 2022)

# ============================================================================
# FORECASTING MODELS
# ============================================================================
ARIMA_ORDER = (2, 1, 2)
SARIMA_ORDER = (1, 1, 1)
SARIMA_SEASONAL_ORDER = (1, 1, 1, 7)

FORECAST_PERIODS = {
    "short": 7,
    "medium": 14,
    "long": 30,
}

# ============================================================================
# ANOMALY DETECTION
# ============================================================================
ANOMALY_Z_THRESHOLD = 2.5
ANOMALY_IQR_MULTIPLIER = 1.5

# ============================================================================
# DASHBOARD — Light theme
# ============================================================================
STREAMLIT_CONFIG = {
    "layout": "wide",
    "title": "Kyiv Air Raid Alert Analysis",
    "page_icon": "🔔",
}

DASHBOARD_REFRESH_INTERVAL = 600  # 10 minutes

# ============================================================================
# LOGGING
# ============================================================================
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# ============================================================================
# DATA QUALITY
# ============================================================================
MIN_ALERT_DURATION = 1     # minutes
MAX_ALERT_DURATION = 1440  # 24 hours

REQUIRED_FIELDS = ["timestamp", "region"]
