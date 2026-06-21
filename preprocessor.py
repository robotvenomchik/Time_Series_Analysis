"""
Data Preprocessor module for Air Raid Alert Analysis MVP
Handles data cleaning, validation, and feature engineering
"""

from datetime import datetime
from typing import Tuple, Dict
import pandas as pd
import numpy as np
from scipy import stats
from config import (
    MIN_ALERT_DURATION,
    MAX_ALERT_DURATION,
    ANOMALY_Z_THRESHOLD,
    ANOMALY_IQR_MULTIPLIER,
)


class DataPreprocessor:
    """Clean and prepare alert data for analysis"""

    @staticmethod
    def validate_alert(alert: Dict) -> bool:
        """
        Validate single alert record
        
        Args:
            alert: Alert dictionary
            
        Returns:
            bool: True if valid
        """
        # Check required fields
        required_fields = ["timestamp", "region", "alert_type"]
        if not all(field in alert for field in required_fields):
            return False

        # Check timestamp format
        try:
            datetime.fromisoformat(alert["timestamp"])
        except (ValueError, TypeError):
            return False

        # Check duration if present
        if alert.get("duration_minutes"):
            duration = alert["duration_minutes"]
            if not (MIN_ALERT_DURATION <= duration <= MAX_ALERT_DURATION):
                return False

        return True

    @staticmethod
    def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean alert dataframe.
        """
        if df.empty:
            return df

        df = df.copy()

        # Convert timestamp to datetime
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

        # Remove rows with invalid timestamps
        df = df.dropna(subset=["timestamp"])

        # Ensure alert_type exists (default for scraped data)
        if "alert_type" not in df.columns:
            df["alert_type"] = "air_raid"

        # Remove duplicates by timestamp + region
        df = df.drop_duplicates(subset=["timestamp", "region"], keep="first")

        # Fill missing durations with global median
        if df["duration_minutes"].isna().any():
            median_dur = df["duration_minutes"].median()
            df["duration_minutes"] = df["duration_minutes"].fillna(
                median_dur if pd.notna(median_dur) else 0
            )

        # Clip outlier durations
        df["is_outlier"] = df["duration_minutes"] > MAX_ALERT_DURATION
        if df["is_outlier"].any():
            mean_valid = df[~df["is_outlier"]]["duration_minutes"].mean()
            df.loc[df["is_outlier"], "duration_minutes"] = mean_valid

        # Sort by timestamp
        df = df.sort_values("timestamp")

        return df.reset_index(drop=True)

    @staticmethod
    def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        Create time-based features for analysis
        
        Args:
            df: Cleaned dataframe with timestamp column
            
        Returns:
            pd.DataFrame: Dataframe with engineered features
        """
        if df.empty:
            return df

        df = df.copy()

        # Ensure timestamp is datetime
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        # Temporal features
        df["hour"] = df["timestamp"].dt.hour
        df["day_of_week"] = df["timestamp"].dt.dayofweek  # 0=Monday, 6=Sunday
        df["day_of_month"] = df["timestamp"].dt.day
        df["week_of_year"] = df["timestamp"].dt.isocalendar().week
        df["month"] = df["timestamp"].dt.month
        df["date"] = df["timestamp"].dt.date

        # Binary features
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
        df["is_night"] = ((df["hour"] >= 22) | (df["hour"] < 6)).astype(int)
        df["is_morning"] = ((df["hour"] >= 6) & (df["hour"] < 12)).astype(int)

        # Time since last alert (by region, in hours)
        df["hours_since_last"] = (
            df.groupby("region")["timestamp"]
            .diff()
            .dt.total_seconds()
            / 3600
        )
        df["hours_since_last"] = df["hours_since_last"].fillna(0)

        # Alert type encoded
        alert_type_mapping = {
            "drone": 1,
            "ballistic": 2,
            "cruise": 3,
            "artillery": 4,
            "unknown": 0,
        }
        df["alert_type_code"] = df["alert_type"].map(alert_type_mapping)

        return df

    @staticmethod
    def aggregate_timeseries(
        df: pd.DataFrame, freq: str = "D"
    ) -> Tuple[pd.DataFrame, Dict]:
        """
        Aggregate data to specified frequency
        
        Args:
            df: Dataframe with timestamp index
            freq: Frequency ('D'=daily, 'H'=hourly, 'W'=weekly)
            
        Returns:
            Tuple of (aggregated dataframe, aggregation stats)
        """
        if df.empty:
            return df, {}

        df = df.copy()
        df.set_index("timestamp", inplace=True)

        # Global aggregation
        agg_global = df.resample(freq).agg(
            {
                "region": "count",  # Count of alerts
                "duration_minutes": ["mean", "max", "min", "std"],
            }
        )

        agg_global.columns = [
            "alert_count",
            "avg_duration",
            "max_duration",
            "min_duration",
            "std_duration",
        ]

        # Fill NaN with 0 for counts, forward fill for other values
        agg_global["alert_count"] = agg_global["alert_count"].fillna(0).astype(int)
        agg_global = agg_global.fillna(method="ffill").fillna(0)

        stats_dict = {
            "total_records": len(df),
            "date_range": f"{df.index.min()} to {df.index.max()}",
            "aggregation_freq": freq,
        }

        return agg_global.reset_index(), stats_dict

    @staticmethod
    def detect_anomalies(
        df: pd.DataFrame, method: str = "zscore"
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Detect anomalies in alert durations
        
        Args:
            df: Dataframe with duration_minutes column
            method: Detection method ('zscore' or 'iqr')
            
        Returns:
            Tuple of (anomalies, normal records)
        """
        if df.empty:
            return df, df

        df = df.copy()

        if method == "zscore":
            z_scores = np.abs(stats.zscore(df["duration_minutes"].fillna(0)))
            anomaly_mask = z_scores > ANOMALY_Z_THRESHOLD
        elif method == "iqr":
            Q1 = df["duration_minutes"].quantile(0.25)
            Q3 = df["duration_minutes"].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - ANOMALY_IQR_MULTIPLIER * IQR
            upper_bound = Q3 + ANOMALY_IQR_MULTIPLIER * IQR
            anomaly_mask = (df["duration_minutes"] < lower_bound) | (
                df["duration_minutes"] > upper_bound
            )
        else:
            raise ValueError(f"Unknown anomaly detection method: {method}")

        anomalies = df[anomaly_mask].copy()
        normal = df[~anomaly_mask].copy()

        return anomalies, normal

    @staticmethod
    def prepare_for_forecasting(
        df: pd.DataFrame, freq: str = "D"
    ) -> pd.DataFrame:
        """
        Prepare data specifically for time series forecasting
        
        Args:
            df: Cleaned dataframe
            freq: Aggregation frequency
            
        Returns:
            pd.DataFrame: Ready for modeling (index=timestamp, y=alert_count)
        """
        # Aggregate to specified frequency
        agg_df, _ = DataPreprocessor.aggregate_timeseries(df, freq=freq)

        # Ensure timestamp column exists and is datetime
        if "timestamp" not in agg_df.columns:
            agg_df["timestamp"] = agg_df.index

        agg_df["timestamp"] = pd.to_datetime(agg_df["timestamp"])
        agg_df = agg_df.sort_values("timestamp")

        # Set timestamp as index
        agg_df.set_index("timestamp", inplace=True)

        # Rename column for forecasting
        agg_df = agg_df[["alert_count"]].astype(int)

        # Fill any gaps in time series with 0
        agg_df = agg_df.asfreq(freq, fill_value=0)

        return agg_df

    @staticmethod
    def get_summary_statistics(df: pd.DataFrame) -> Dict:
        """
        Get summary statistics from dataframe
        
        Args:
            df: Alert dataframe
            
        Returns:
            Dict with summary statistics
        """
        if df.empty:
            return {}

        duration_col = "duration_minutes"

        stats_dict = {
            "total_alerts": len(df),
            "date_range": f"{df['timestamp'].min()} to {df['timestamp'].max()}",
            "avg_duration_minutes": round(df[duration_col].mean(), 2),
            "median_duration_minutes": round(df[duration_col].median(), 2),
            "max_duration_minutes": round(df[duration_col].max(), 2),
            "min_duration_minutes": round(df[duration_col].min(), 2),
            "std_duration_minutes": round(df[duration_col].std(), 2),
            "total_regions": df["region"].nunique(),
            "affected_regions": df["region"].unique().tolist(),
            "alert_types": df["alert_type"].unique().tolist(),
        }

        return stats_dict


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def full_preprocessing_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run complete preprocessing pipeline
    
    Args:
        df: Raw dataframe
        
    Returns:
        pd.DataFrame: Fully processed dataframe
    """
    preprocessor = DataPreprocessor()

    # 1. Clean
    df = preprocessor.clean_dataframe(df)

    # 2. Engineer features
    df = preprocessor.engineer_features(df)

    return df
