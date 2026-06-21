"""
Real Data Scraper for Kyiv Air Raid Alerts
Source: https://kyiv.digital/storage/air-alert/stats.html

The page contains a full HTML table of every alert since Feb 24, 2022.
Each row is either:
  🔴 "Повітряна тривога!" - alert start
  🟢 "Відбій тривоги"     - all clear (with duration)

No API key required.
"""

import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KYIV_STATS_URL = "https://kyiv.digital/storage/air-alert/stats.html"

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
}


# ============================================================================
# UKRAINIAN DURATION PARSER
# ============================================================================


def parse_ukrainian_duration(text: str) -> Optional[float]:
    """
    Parse Ukrainian duration strings into total minutes.

    Examples:
        "38 хвилин"              → 38.0
        "1 годину 23 хвилини"   → 83.0
        "5 годин 9 хвилин"      → 309.0
        "2 хвилини"              → 2.0
        "24:00:54"               → 1440.9
    """
    if not text:
        return None

    text = text.strip()

    # Handle HH:MM:SS format (e.g. "24:00:54")
    hms_match = re.search(r"(\d+):(\d{2}):(\d{2})", text)
    if hms_match:
        h = int(hms_match.group(1))
        m = int(hms_match.group(2))
        s = int(hms_match.group(3))
        return round(h * 60 + m + s / 60, 2)

    total_minutes = 0.0

    # Hours: "1 годину", "2 години", "5 годин", "1 год"
    hour_match = re.search(r"(\d+)\s*годин", text, re.IGNORECASE)
    if hour_match:
        total_minutes += int(hour_match.group(1)) * 60

    # Minutes: "38 хвилин", "23 хвилини", "1 хвилину"
    min_match = re.search(r"(\d+)\s*хвилин", text, re.IGNORECASE)
    if min_match:
        total_minutes += int(min_match.group(1))

    if total_minutes > 0:
        return round(total_minutes, 2)

    return None


# ============================================================================
# TIMESTAMP PARSER
# ============================================================================


def parse_kyiv_timestamp(text: str) -> Optional[datetime]:
    """
    Parse timestamp strings from kyiv.digital format.

    Formats seen:
        "12:18 21.06.26"   → datetime(2026, 6, 21, 12, 18)
        "04:07 21.06.26"   → datetime(2026, 6, 21, 4, 7)
    """
    text = text.strip()

    # Primary format: "HH:MM DD.MM.YY"
    match = re.search(r"(\d{1,2}):(\d{2})\s+(\d{1,2})\.(\d{2})\.(\d{2})", text)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2))
        day = int(match.group(3))
        month = int(match.group(4))
        year_short = int(match.group(5))
        year = 2000 + year_short  # 26 → 2026, 22 → 2022
        try:
            return datetime(year, month, day, hour, minute)
        except ValueError:
            return None

    return None


# ============================================================================
# MAIN SCRAPER
# ============================================================================


class KyivAlertScraper:
    """
    Scrape full Kyiv alert history from kyiv.digital.
    Returns list of parsed alert records (start time + duration).
    """

    def __init__(self, timeout: int = 30):
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)
        self.timeout = timeout

    def fetch_html(self) -> Optional[str]:
        """Download the page HTML."""
        try:
            logger.info(f"Fetching: {KYIV_STATS_URL}")
            response = self.session.get(KYIV_STATS_URL, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "utf-8"
            logger.info(f"✓ Fetched {len(response.text):,} characters")
            return response.text
        except requests.RequestException as e:
            logger.error(f"Failed to fetch page: {e}")
            return None

    def parse_table_rows(self, html: str) -> List[Tuple[str, str, str]]:
        """
        Parse all <tr> rows from the alert history table.

        Returns list of (timestamp_str, status_str, duration_str) tuples.
        """
        soup = BeautifulSoup(html, "html.parser")

        rows = []
        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) >= 2:
                ts_text = tds[0].get_text(strip=True)
                status_text = tds[1].get_text(strip=True)
                duration_text = tds[2].get_text(strip=True) if len(tds) > 2 else ""
                rows.append((ts_text, status_text, duration_text))

        logger.info(f"Found {len(rows)} table rows")
        return rows

    def build_alert_records(
        self, rows: List[Tuple[str, str, str]]
    ) -> List[Dict]:
        """
        Convert raw table rows into structured alert records.

        Strategy:
        - 🔴 rows = alert start
        - 🟢 rows = all clear, with duration on the same row
        - We match each all-clear back to the preceding alert start
        - Duration is taken from the all-clear row text
        """
        alerts = []
        pending_start: Optional[datetime] = None
        alert_index = 0

        for ts_str, status_str, duration_str in rows:
            ts = parse_kyiv_timestamp(ts_str)
            if ts is None:
                continue

            is_start = "тривога" in status_str.lower() and "відбій" not in status_str.lower()
            is_clear = "відбій" in status_str.lower()

            if is_start:
                pending_start = ts

            elif is_clear and pending_start is not None:
                duration_min = parse_ukrainian_duration(duration_str)

                # Calculate duration from timestamps as fallback
                if duration_min is None or duration_min <= 0:
                    diff = pending_start - ts  # rows are newest-first
                    # rows are in descending order, so start > clear by index
                    diff_abs = abs((pending_start - ts).total_seconds() / 60)
                    if 0 < diff_abs < 1440:
                        duration_min = round(diff_abs, 2)

                if duration_min is None:
                    duration_min = 0.0

                # Validate duration
                if duration_min > 1440:  # > 24h = likely error
                    duration_min = 0.0

                alert_id = f"kyiv_{pending_start.strftime('%Y%m%d_%H%M')}_{alert_index}"
                all_clear_dt = ts

                alerts.append({
                    "id": alert_id,
                    "timestamp": pending_start.isoformat(),
                    "all_clear_time": all_clear_dt.isoformat(),
                    "region": "Kyiv",
                    "alert_type": "air_raid",
                    "duration_minutes": duration_min,
                    "latitude": 50.4501,
                    "longitude": 30.5234,
                    "severity_level": 3,
                    "source": "kyiv.digital",
                })

                alert_index += 1
                pending_start = None

        logger.info(f"✓ Built {len(alerts)} complete alert records")
        return alerts

    def scrape(self) -> List[Dict]:
        """
        Full pipeline: fetch → parse → return alert records.
        """
        html = self.fetch_html()
        if html is None:
            return []

        rows = self.parse_table_rows(html)
        if not rows:
            logger.warning("No table rows found in HTML")
            return []

        alerts = self.build_alert_records(rows)
        return alerts

    def get_current_status(self, html: Optional[str] = None) -> Dict:
        """
        Determine if there is currently an active alert in Kyiv
        by checking the first row of the table.

        Returns:
            {"active": bool, "since": Optional[datetime], "source": str}
        """
        if html is None:
            html = self.fetch_html()
        if html is None:
            return {"active": False, "since": None, "source": "unknown"}

        rows = self.parse_table_rows(html)
        if not rows:
            return {"active": False, "since": None, "source": "kyiv.digital"}

        # First row = most recent event
        ts_str, status_str, _ = rows[0]
        ts = parse_kyiv_timestamp(ts_str)
        is_active = "тривога" in status_str.lower() and "відбій" not in status_str.lower()

        return {
            "active": is_active,
            "since": ts,
            "source": "kyiv.digital",
        }


# ============================================================================
# STANDALONE TEST
# ============================================================================

if __name__ == "__main__":
    scraper = KyivAlertScraper()
    alerts = scraper.scrape()

    if alerts:
        print(f"\n{'='*60}")
        print(f"KYIV ALERT SCRAPER — {len(alerts)} records found")
        print(f"{'='*60}")
        print(f"Earliest: {alerts[-1]['timestamp']}")
        print(f"Latest:   {alerts[0]['timestamp']}")
        durations = [a["duration_minutes"] for a in alerts if a["duration_minutes"] > 0]
        if durations:
            print(f"Avg duration: {sum(durations)/len(durations):.1f} min")
            print(f"Max duration: {max(durations):.1f} min")
        print(f"\nSample (first 5):")
        for a in alerts[:5]:
            print(f"  {a['timestamp']} -> {a['duration_minutes']:.0f} min")
    else:
        print("No alerts scraped. Check internet connection.")
