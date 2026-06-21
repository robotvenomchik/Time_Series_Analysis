"""
Data Collector for Kyiv Air Raid Alert Analysis
Uses real data scraped from kyiv.digital — no mock data, no API keys.
"""

import logging
from typing import List, Dict
import pandas as pd
from config import DATABASE_PATH
from database import AlertDatabase
from real_data_scraper import KyivAlertScraper

logger = logging.getLogger(__name__)


class KyivDataCollector:
    """
    Collect Kyiv air raid alert data from kyiv.digital.
    Stores results in SQLite for fast dashboard queries.
    """

    def __init__(self):
        self.scraper = KyivAlertScraper()
        self.db = AlertDatabase()

    def collect_all_history(self) -> int:
        """
        Scrape full alert history and store in database.
        Safe to call multiple times — uses INSERT OR REPLACE.

        Returns:
            Number of alerts stored.
        """
        logger.info("Collecting full Kyiv alert history from kyiv.digital...")
        alerts = self.scraper.scrape()

        if not alerts:
            logger.error("Scraper returned 0 alerts. Is the site reachable?")
            return 0

        count = self.db.insert_alerts_batch(alerts)
        logger.info(f"✓ Stored {count} alerts in database")
        return count

    def get_current_status(self) -> Dict:
        """
        Check if there is an active alert in Kyiv right now.
        Re-fetches the page each time (live check).

        Returns:
            dict with 'active' (bool) and 'since' (datetime or None)
        """
        return self.scraper.get_current_status()

    def get_data(self, days: int = 1500) -> pd.DataFrame:
        """Load stored data from database."""
        return self.db.get_alerts(days=days, region="Kyiv")

    def get_db(self) -> AlertDatabase:
        return self.db


def get_collector() -> KyivDataCollector:
    """Factory function — use in Streamlit app."""
    return KyivDataCollector()
