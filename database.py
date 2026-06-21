"""
Database module for Air Raid Alert Analysis MVP
Handles SQLite setup, table creation, and data operations
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
from config import DATABASE_PATH, REGIONS, KYIV_LAT, KYIV_LON

# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================


class AlertDatabase:
    """Manage SQLite database for alert data"""

    def __init__(self, db_path: Path = DATABASE_PATH):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self.init_db()

    def init_db(self):
        """Create tables if they don't exist"""
        self.connect()

        # Create alerts table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                region TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                duration_minutes REAL,
                all_clear_time TEXT,
                latitude REAL,
                longitude REAL,
                severity_level INTEGER,
                source TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (region) REFERENCES regions(name)
            )
        """)

        # Create regions table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS regions (
                name TEXT PRIMARY KEY,
                latitude REAL,
                longitude REAL
            )
        """)

        # Create forecasts table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                forecast_date TEXT NOT NULL,
                forecast_period_days INTEGER,
                predictions TEXT,
                metrics TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create anomalies table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id TEXT NOT NULL,
                anomaly_type TEXT,
                z_score REAL,
                severity TEXT,
                detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (alert_id) REFERENCES alerts(id)
            )
        """)

        # Create indexes for faster queries
        self.cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_timestamp ON alerts(timestamp)"
        )
        self.cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_region ON alerts(region)"
        )
        self.cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_alert_type ON alerts(alert_type)"
        )

        # Insert regions if they don't exist
        for region in REGIONS:
            self.cursor.execute(
                "INSERT OR IGNORE INTO regions (name) VALUES (?)", (region,)
            )

        self.conn.commit()
        print("[OK] Database initialized")

    def connect(self):
        """Establish database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(str(self.db_path))
            self.cursor = self.conn.cursor()

    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    # ========================================================================
    # CRUD OPERATIONS
    # ========================================================================

    def insert_alert(self, alert: Dict) -> bool:
        """
        Insert or replace an alert record
        
        Args:
            alert: Dictionary with alert data
            
        Returns:
            bool: True if successful
        """
        try:
            self.cursor.execute("""
                INSERT OR REPLACE INTO alerts
                (id, timestamp, region, alert_type, duration_minutes, 
                 all_clear_time, latitude, longitude, severity_level, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.get("id"),
                alert.get("timestamp"),
                alert.get("region"),
                alert.get("alert_type"),
                alert.get("duration_minutes"),
                alert.get("all_clear_time"),
                alert.get("latitude"),
                alert.get("longitude"),
                alert.get("severity_level"),
                alert.get("source", "api"),
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error inserting alert: {e}")
            return False

    def insert_alerts_batch(self, alerts: List[Dict]) -> int:
        """
        Insert multiple alerts
        
        Args:
            alerts: List of alert dictionaries
            
        Returns:
            int: Number of alerts inserted
        """
        count = 0
        for alert in alerts:
            if self.insert_alert(alert):
                count += 1
        return count

    @staticmethod
    def _read_alerts(
        conn: sqlite3.Connection,
        days: int = 90,
        region: Optional[str] = None,
        alert_type: Optional[str] = None,
    ) -> pd.DataFrame:
        if days and days > 0:
            query = "SELECT * FROM alerts WHERE timestamp > datetime('now', '-' || ? || ' days')"
            params = [days]
        else:
            query = "SELECT * FROM alerts WHERE 1=1"
            params = []

        if region:
            query += " AND region = ?"
            params.append(region)

        if alert_type:
            query += " AND alert_type = ?"
            params.append(alert_type)

        query += " ORDER BY timestamp ASC"

        df = pd.read_sql_query(query, conn, params=params)

        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])

        return df

    def get_alerts(
        self,
        days: int = 90,
        region: Optional[str] = None,
        alert_type: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Retrieve alerts from database.

        Args:
            days: Number of days to look back. 0 or negative = all records.
            region: Filter by region (optional)
            alert_type: Filter by alert type (optional)

        Returns:
            pd.DataFrame: Alert data
        """
        return self._read_alerts(self.conn, days, region, alert_type)

    @classmethod
    def fetch_alerts(
        cls,
        days: int = 90,
        region: Optional[str] = None,
        alert_type: Optional[str] = None,
        db_path: Path = DATABASE_PATH,
    ) -> pd.DataFrame:
        """Thread-safe read using a short-lived connection per call."""
        with sqlite3.connect(str(db_path)) as conn:
            return cls._read_alerts(conn, days, region, alert_type)

    def get_total_count(self) -> int:
        """Get total number of alerts in database."""
        self.cursor.execute("SELECT COUNT(*) FROM alerts")
        return self.cursor.fetchone()[0]

    @classmethod
    def fetch_total_count(cls, db_path: Path = DATABASE_PATH) -> int:
        """Thread-safe count using a short-lived connection per call."""
        with sqlite3.connect(str(db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM alerts")
            return cursor.fetchone()[0]

    def get_alert_by_id(self, alert_id: str) -> Optional[Dict]:
        """Get single alert by ID"""
        self.cursor.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [description[0] for description in self.cursor.description]
            return dict(zip(columns, row))
        return None

    def get_alert_count(self, days: int = 90) -> int:
        """Get total number of alerts in time period"""
        self.cursor.execute(
            "SELECT COUNT(*) FROM alerts WHERE timestamp > datetime('now', '-' || ? || ' days')",
            (days,),
        )
        return self.cursor.fetchone()[0]

    def delete_old_alerts(self, days: int = 365) -> int:
        """Delete alerts older than specified days"""
        self.cursor.execute(
            "DELETE FROM alerts WHERE timestamp < datetime('now', '-' || ? || ' days')",
            (days,),
        )
        self.conn.commit()
        return self.cursor.rowcount

    # ========================================================================
    # FORECAST OPERATIONS
    # ========================================================================

    def save_forecast(
        self,
        model_name: str,
        forecast_period_days: int,
        predictions: str,
        metrics: str,
    ) -> int:
        """Save forecast to database"""
        self.cursor.execute("""
            INSERT INTO forecasts
            (model_name, forecast_date, forecast_period_days, predictions, metrics)
            VALUES (?, ?, ?, ?, ?)
        """, (
            model_name,
            datetime.now().isoformat(),
            forecast_period_days,
            predictions,
            metrics,
        ))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_latest_forecast(
        self, model_name: str = None
    ) -> Optional[pd.DataFrame]:
        """Get latest forecast"""
        query = "SELECT * FROM forecasts"
        params = []

        if model_name:
            query += " WHERE model_name = ?"
            params.append(model_name)

        query += " ORDER BY created_at DESC LIMIT 1"

        df = pd.read_sql_query(query, self.conn, params=params)
        return df if not df.empty else None

    # ========================================================================
    # ANOMALY OPERATIONS
    # ========================================================================

    def save_anomaly(
        self,
        alert_id: str,
        anomaly_type: str,
        z_score: float,
        severity: str,
    ) -> int:
        """Save detected anomaly"""
        self.cursor.execute("""
            INSERT INTO anomalies
            (alert_id, anomaly_type, z_score, severity)
            VALUES (?, ?, ?, ?)
        """, (alert_id, anomaly_type, z_score, severity))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_anomalies(self, days: int = 30) -> pd.DataFrame:
        """Get recent anomalies"""
        query = """
            SELECT a.*, ale.timestamp, ale.region, ale.duration_minutes
            FROM anomalies a
            JOIN alerts ale ON a.alert_id = ale.id
            WHERE a.detected_at > datetime('now', '-' || ? || ' days')
            ORDER BY a.detected_at DESC
        """
        df = pd.read_sql_query(query, self.conn, params=[days])

        if not df.empty:
            df["detected_at"] = pd.to_datetime(df["detected_at"])
            df["timestamp"] = pd.to_datetime(df["timestamp"])

        return df

    # ========================================================================
    # STATISTICS
    # ========================================================================

    def get_statistics(self, days: int = 90) -> Dict:
        """Get summary statistics for alerts"""
        df = self.get_alerts(days=days)

        if df.empty:
            return {
                "total_alerts": 0,
                "avg_duration": 0,
                "max_duration": 0,
                "affected_regions": 0,
            }

        stats = {
            "total_alerts": len(df),
            "avg_duration": df["duration_minutes"].mean() if not df["duration_minutes"].isna().all() else 0,
            "max_duration": df["duration_minutes"].max() if not df["duration_minutes"].isna().all() else 0,
            "min_duration": df["duration_minutes"].min() if not df["duration_minutes"].isna().all() else 0,
            "affected_regions": df["region"].nunique(),
            "alert_types": df["alert_type"].unique().tolist(),
        }

        return stats

    def get_regional_stats(self, days: int = 90) -> pd.DataFrame:
        """Get statistics grouped by region"""
        df = self.get_alerts(days=days)

        if df.empty:
            return pd.DataFrame()

        regional_stats = df.groupby("region").agg({
            "id": "count",
            "duration_minutes": ["mean", "max", "min"],
            "alert_type": "nunique",
        }).round(2)

        regional_stats.columns = ["alert_count", "avg_duration", "max_duration", "min_duration", "alert_types"]
        return regional_stats.sort_values("alert_count", ascending=False)

    def close(self):
        """Close database connection"""
        self.disconnect()


# ============================================================================
# HELPER FUNCTION
# ============================================================================


def get_db() -> AlertDatabase:
    """Factory function to get database instance"""
    return AlertDatabase()


def fetch_alerts(
    days: int = 90,
    region: Optional[str] = None,
    alert_type: Optional[str] = None,
    db_path: Path = DATABASE_PATH,
) -> pd.DataFrame:
    """Thread-safe read using a short-lived connection per call."""
    return AlertDatabase.fetch_alerts(
        days=days, region=region, alert_type=alert_type, db_path=db_path
    )


def fetch_total_count(db_path: Path = DATABASE_PATH) -> int:
    """Thread-safe count using a short-lived connection per call."""
    return AlertDatabase.fetch_total_count(db_path=db_path)
