"""
Forecasting Models module for Air Raid Alert Analysis MVP
Simple algorithmic forecast + optional time series analysis helpers
"""

from datetime import datetime
from typing import Dict, Tuple, Optional
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller
from sklearn.metrics import mean_absolute_error, mean_squared_error
from config import (
    SARIMA_ORDER,
    SARIMA_SEASONAL_ORDER,
    MODELS_DIR,
    FORECAST_PERIODS,
)


class SimpleAlertForecaster:
    """
    Simple forecast algorithm — no model fitting, always works.

    For each future day:
      1. recent_level = average alerts over the last 7 days
      2. long_level   = average alerts over the last 30 days (or all data if shorter)
      3. baseline     = 70% recent + 30% long-term level
      4. weekday_adj  = (historical avg for that weekday) / (overall avg)
      5. forecast     = max(0, baseline * weekday_adj)
      6. spread       = std dev of historical counts for that weekday
      7. lower/upper  = forecast +/- spread (clipped at 0)
    """

    RECENT_DAYS = 7
    LONG_DAYS = 30

    def forecast(self, ts_data: pd.Series, periods: int = 7) -> pd.DataFrame:
        """Generate forecast from daily alert counts."""
        series = ts_data.dropna().astype(float)
        if series.empty:
            raise ValueError("No data to forecast")

        if not isinstance(series.index, pd.DatetimeIndex):
            series.index = pd.to_datetime(series.index)

        series = series.sort_index()
        overall_avg = series.mean()
        if overall_avg <= 0:
            overall_avg = 1.0

        by_weekday = series.groupby(series.index.dayofweek)
        weekday_avg = by_weekday.mean()
        weekday_std = by_weekday.std().fillna(series.std())
        if weekday_std.isna().all() or (weekday_std == 0).all():
            weekday_std = pd.Series(series.std(), index=range(7)).fillna(1.0)

        recent_n = min(self.RECENT_DAYS, len(series))
        long_n = min(self.LONG_DAYS, len(series))
        recent_level = series.iloc[-recent_n:].mean()
        long_level = series.iloc[-long_n:].mean()
        baseline = 0.7 * recent_level + 0.3 * long_level

        last_date = series.index[-1]
        future_dates = pd.date_range(
            start=last_date + pd.Timedelta(days=1),
            periods=periods,
            freq="D",
        )

        rows = []
        for dt in future_dates:
            wd = dt.dayofweek
            seasonal = weekday_avg.get(wd, overall_avg) / overall_avg
            point = max(0.0, baseline * seasonal)
            spread = weekday_std.get(wd, series.std())
            if pd.isna(spread) or spread <= 0:
                spread = max(series.std(), 0.5)
            rows.append({
                "forecast": point,
                "lower_ci": max(0.0, point - spread),
                "upper_ci": point + spread,
            })

        return pd.DataFrame(rows, index=future_dates).rename_axis("timestamp")


def forecast_daily_alerts(ts_data: pd.Series, periods: int = 7) -> pd.DataFrame:
    """Convenience wrapper for the simple forecast algorithm."""
    return SimpleAlertForecaster().forecast(ts_data, periods=periods)


class SARIMAForecaster:
    """SARIMA time series forecasting model"""

    def __init__(
        self,
        order: Tuple = SARIMA_ORDER,
        seasonal_order: Tuple = SARIMA_SEASONAL_ORDER,
        model_path: Path = None,
    ):
        """
        Initialize SARIMA model
        
        Args:
            order: ARIMA order (p, d, q)
            seasonal_order: Seasonal order (P, D, Q, s)
            model_path: Path to save/load model
        """
        self.order = order
        self.seasonal_order = seasonal_order
        self.model = None
        self.fitted_model = None
        self.last_training_date = None
        self.model_path = model_path or MODELS_DIR / "sarima_model.pkl"

    def fit(self, ts_data: pd.Series) -> bool:
        """
        Train SARIMA model
        
        Args:
            ts_data: Time series data (pandas Series with DatetimeIndex)
            
        Returns:
            bool: True if training successful
        """
        try:
            print(f"Training SARIMA{self.order}{self.seasonal_order}...")

            # Check if data is stationary
            adf_result = adfuller(ts_data.dropna(), autolag="AIC")
            stationarity_p = adf_result[1]

            if stationarity_p > 0.05:
                print(
                    f"  [WARN] Series is non-stationary (p={stationarity_p:.4f}), "
                    f"differencing should help"
                )

            # Fit SARIMA model
            self.model = SARIMAX(
                ts_data,
                order=self.order,
                seasonal_order=self.seasonal_order,
                enforce_stationarity=False,
                enforce_invertibility=False,
            )

            self.fitted_model = self.model.fit(disp=False, maxiter=200)
            self.last_training_date = datetime.now()

            print(f"[OK] Model trained successfully")
            print(f"  AIC: {self.fitted_model.aic:.2f}")
            print(f"  BIC: {self.fitted_model.bic:.2f}")

            return True

        except Exception as e:
            print(f"[ERROR] Error training model: {e}")
            return False

    def forecast(self, periods: int = 7) -> Optional[pd.DataFrame]:
        """
        Generate forecast
        
        Args:
            periods: Number of periods to forecast
            
        Returns:
            pd.DataFrame with forecast and confidence intervals
        """
        if self.fitted_model is None:
            print("Model not trained yet. Call fit() first.")
            return None

        try:
            forecast_obj = self.fitted_model.get_forecast(steps=periods)
            forecast_df = forecast_obj.summary_frame()

            # Rename columns for clarity
            forecast_df = forecast_df.rename(
                columns={
                    "mean": "forecast",
                    "mean_ci_lower": "lower_ci",
                    "mean_ci_upper": "upper_ci",
                }
            )

            # Ensure non-negative forecasts (alert count can't be negative)
            forecast_df["forecast"] = forecast_df["forecast"].clip(lower=0)
            forecast_df["lower_ci"] = forecast_df["lower_ci"].clip(lower=0)

            return forecast_df[["forecast", "lower_ci", "upper_ci"]]

        except Exception as e:
            print(f"Error generating forecast: {e}")
            return None

    def get_diagnostic_info(self) -> Dict:
        """Get model diagnostic information"""
        if self.fitted_model is None:
            return {}

        return {
            "aic": round(self.fitted_model.aic, 2),
            "bic": round(self.fitted_model.bic, 2),
            "parameters": self.fitted_model.params.to_dict(),
            "last_training": self.last_training_date.isoformat()
            if self.last_training_date
            else None,
        }

    def save(self, path: Path = None):
        """Save model to disk"""
        path = path or self.model_path
        if self.fitted_model:
            joblib.dump(self.fitted_model, path)
            print(f"[OK] Model saved to {path}")

    def load(self, path: Path = None):
        """Load model from disk"""
        path = path or self.model_path
        if path.exists():
            self.fitted_model = joblib.load(path)
            print(f"[OK] Model loaded from {path}")
            return True
        return False


class TimeSeriesAnalyzer:
    """Analyze time series properties"""

    @staticmethod
    def decompose(ts_data: pd.Series, period: int = 7) -> Dict:
        """
        Decompose time series into trend, seasonal, and residual
        
        Args:
            ts_data: Time series data
            period: Period for seasonal decomposition
            
        Returns:
            Dict with decomposition components
        """
        if len(ts_data) < 2 * period:
            print("Not enough data for decomposition")
            return {}

        try:
            decomposition = seasonal_decompose(ts_data, model="additive", period=period)

            return {
                "trend": decomposition.trend,
                "seasonal": decomposition.seasonal,
                "residual": decomposition.resid,
                "observed": decomposition.observed,
            }

        except Exception as e:
            print(f"Error decomposing series: {e}")
            return {}

    @staticmethod
    def test_stationarity(ts_data: pd.Series) -> Dict:
        """
        Test if time series is stationary (Augmented Dickey-Fuller test)
        
        Args:
            ts_data: Time series data
            
        Returns:
            Dict with test results
        """
        ts_clean = ts_data.dropna()

        if len(ts_clean) < 10:
            return {"stationary": False, "message": "Not enough data"}

        result = adfuller(ts_clean, autolag="AIC")

        return {
            "statistic": round(result[0], 4),
            "p_value": round(result[1], 4),
            "stationary": result[1] < 0.05,
            "critical_values": {
                "1%": round(result[4].get("1%", 0), 2),
                "5%": round(result[4].get("5%", 0), 2),
                "10%": round(result[4].get("10%", 0), 2),
            },
            "message": "Stationary (reject null hypothesis)"
            if result[1] < 0.05
            else "Non-stationary (fail to reject null hypothesis)",
        }

    @staticmethod
    def calculate_metrics(actual: np.ndarray, predicted: np.ndarray) -> Dict:
        """
        Calculate forecasting metrics
        
        Args:
            actual: Actual values
            predicted: Predicted values
            
        Returns:
            Dict with metrics
        """
        mae = mean_absolute_error(actual, predicted)
        rmse = np.sqrt(mean_squared_error(actual, predicted))
        mape = np.mean(np.abs((actual - predicted) / (actual + 1))) * 100

        return {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "mape": round(mape, 2),
        }


class ForecastingPipeline:
    """High-level forecasting pipeline using the simple algorithm."""

    def __init__(self, ts_data: pd.Series):
        """
        Initialize pipeline
        
        Args:
            ts_data: Time series data
        """
        self.ts_data = ts_data
        self.forecaster = SimpleAlertForecaster()
        self.analyzer = TimeSeriesAnalyzer()
        self.forecast_cache = None

    def run_full_analysis(self) -> Dict:
        """
        Run complete analysis pipeline
        
        Returns:
            Dict with all analysis results
        """
        print("\n=== Running Full Time Series Analysis ===\n")

        # 1. Test stationarity
        print("1. Testing stationarity...")
        stationarity_result = self.analyzer.test_stationarity(self.ts_data)
        print(f"   {stationarity_result['message']}")

        # 2. Decomposition
        print("\n2. Decomposing time series...")
        decomposition = self.analyzer.decompose(self.ts_data)

        # 3. Generate forecast
        print("\n3. Generating forecast (simple algorithm)...")
        forecast = self.forecaster.forecast(
            self.ts_data, periods=FORECAST_PERIODS["long"]
        )

        self.forecast_cache = forecast

        print("\n=== Analysis Complete ===\n")

        return {
            "stationarity": stationarity_result,
            "decomposition": decomposition,
            "model_diagnostics": {"method": "simple_moving_average_weekday"},
            "forecast": forecast,
        }

    def get_forecast(self, periods: int = 7) -> Optional[pd.DataFrame]:
        """Return forecast for specified periods."""
        try:
            return self.forecaster.forecast(self.ts_data, periods=periods)
        except Exception as e:
            print(f"[ERROR] Forecast failed: {e}")
            return None

    def save_model(self):
        """No-op for simple forecaster (kept for API compatibility)."""
        pass

    def load_model(self) -> bool:
        """No-op for simple forecaster (kept for API compatibility)."""
        return False


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def create_and_train_forecaster(ts_data: pd.Series) -> SimpleAlertForecaster:
    """
    Quick function to create a forecaster and verify data is usable.
    
    Args:
        ts_data: Time series data
        
    Returns:
        SimpleAlertForecaster instance
    """
    forecaster = SimpleAlertForecaster()
    forecaster.forecast(ts_data, periods=1)
    return forecaster
