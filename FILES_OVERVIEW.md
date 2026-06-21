# 📦 MVP Files Overview

## Complete file structure and descriptions

```
mvp_project/
│
├── 📄 QUICKSTART.md              [START HERE] 5-minute setup guide
├── 📄 README.md                  Full documentation & API reference
├── 📄 FILES_OVERVIEW.md          This file
│
├── 🐍 app.py                     Main Streamlit dashboard (700+ lines)
├── 🐍 config.py                  Configuration & constants
├── 🐍 setup.py                   One-time initialization script
├── 🐍 database.py                SQLite database management
├── 🐍 data_collector.py          Data collection (mock + real API)
├── 🐍 preprocessor.py            Data cleaning & feature engineering
├── 🐍 models.py                  SARIMA forecasting model
│
├── 📋 requirements.txt            Python dependencies
│
├── 📁 data/                       Data directory
│   ├── alerts.db                 SQLite database (auto-created)
│   └── mock_alerts.csv           Mock data backup (auto-created)
│
├── 📁 models/                     Saved models directory
│   └── sarima_model.pkl          Trained SARIMA model (auto-created)
│
└── 📁 logs/                       Logs directory (auto-created)
```

---

## 📋 File Descriptions

### 1️⃣ QUICKSTART.md
**What:** 5-minute setup guide  
**Read this:** First, before anything else  
**Contains:**
- Step-by-step installation
- How to run the app
- Common troubleshooting
- First things to try

**Length:** ~200 lines

---

### 2️⃣ README.md
**What:** Complete documentation  
**Read this:** After running the app, for deeper understanding  
**Contains:**
- Project overview
- Installation instructions
- Project structure explanation
- Dashboard page descriptions
- Module API documentation
- Workflow examples
- Development roadmap

**Length:** ~600 lines

---

### 3️⃣ config.py
**What:** Centralized configuration file  
**Purpose:** All settings, paths, constants in one place  
**Contains:**
```python
# Paths
BASE_DIR, DATA_DIR, MODELS_DIR, LOGS_DIR

# Database
DATABASE_PATH, DATABASE_URL

# Data sources
REGIONS, ALERT_TYPES

# Model parameters
ARIMA_ORDER, SARIMA_ORDER, SARIMA_SEASONAL_ORDER

# Anomaly detection
ANOMALY_Z_THRESHOLD, ANOMALY_IQR_MULTIPLIER

# And more...
```

**Edit for:** Changing forecast periods, anomaly thresholds, or adding new regions

**Length:** ~120 lines

---

### 4️⃣ database.py
**What:** SQLite database management  
**Purpose:** CRUD operations for alert data  
**Main Class:** `AlertDatabase`  
**Key Methods:**
```python
.init_db()                      # Create tables
.insert_alert(alert)           # Add single alert
.insert_alerts_batch(alerts)   # Add multiple
.get_alerts(days, region)      # Query data
.get_statistics(days)          # Summary stats
.save_forecast(...)            # Store predictions
.get_anomalies(days)           # Get flagged alerts
```

**Database Tables:**
- `alerts` - Main alert data
- `regions` - Region information
- `forecasts` - Model predictions
- `anomalies` - Detected anomalies

**Length:** ~350 lines

---

### 5️⃣ data_collector.py
**What:** Data ingestion (API or mock)  
**Purpose:** Fetch and load alert data  
**Main Classes:**
- `MockDataGenerator` - Generate realistic test data
- `AlertDataCollector` - Handle data collection

**Key Methods:**
```python
.generate_mock_alerts(days, alerts_per_day)  # Create test data
.collect_initial_data(days)                  # One-time setup
.fetch_real_time()                          # Real-time updates
.get_current_data(days)                      # Get from DB
```

**Features:**
- Realistic time distribution
- Regional bias (Kyiv 40% of time)
- Variable duration (5-120 minutes)
- Mock data saved to CSV

**Length:** ~200 lines

---

### 6️⃣ preprocessor.py
**What:** Data cleaning and feature engineering  
**Purpose:** Prepare raw data for analysis  
**Main Class:** `DataPreprocessor`  
**Key Methods:**
```python
.validate_alert(alert)                      # Check single alert
.clean_dataframe(df)                        # Remove duplicates, handle NaN
.engineer_features(df)                      # Add time-based features
.aggregate_timeseries(df, freq)            # Resample data
.detect_anomalies(df, method)               # Find outliers
.prepare_for_forecasting(df, freq)          # Ready for models
.get_summary_statistics(df)                 # Summary stats
```

**Features Added:**
- hour, day_of_week, month, day_of_month
- is_weekend, is_night, is_morning
- hours_since_last (time between alerts)
- alert_type_code (encoded types)
- Rolling aggregations

**Length:** ~350 lines

---

### 7️⃣ models.py
**What:** Time series forecasting models  
**Purpose:** SARIMA model for alert prediction  
**Main Classes:**
- `SARIMAForecaster` - Train & predict with SARIMA
- `TimeSeriesAnalyzer` - Analyze time series properties
- `ForecastingPipeline` - High-level API

**Key Methods:**
```python
forecaster.fit(ts_data)                     # Train model
forecaster.forecast(periods)                # Generate predictions
forecaster.get_diagnostic_info()            # AIC, BIC, etc.
forecaster.save() / .load()                 # Persist model

analyzer.test_stationarity(ts_data)         # ADF test
analyzer.decompose(ts_data, period)         # Trend + Seasonal
analyzer.calculate_metrics(actual, pred)    # MAE, RMSE, MAPE
```

**Model Details:**
- **SARIMA(1,1,1)(1,1,1,7)**
  - Autoregressive + Moving Average
  - Weekly seasonality
  - Non-stationary handling

**Length:** ~400 lines

---

### 8️⃣ app.py
**What:** Main Streamlit interactive dashboard  
**Purpose:** User-facing visualization & analysis  
**Main Pages:**
1. **Dashboard** - Overview, metrics, charts
2. **Forecast** - Predictions with CI
3. **Analysis** - Deep dive statistics
4. **Data Management** - Database operations

**Key Features:**
- Real-time charts (Plotly)
- Interactive filtering (regions, dates)
- Responsive layout
- Caching for performance

**Data Flow:**
```
User interacts → Sidebar controls → Load data 
→ Preprocess → Visualize → Display
```

**Length:** ~700 lines

---

### 9️⃣ setup.py
**What:** One-time initialization script  
**Purpose:** Setup everything at first run  
**Does:**
1. Create directories
2. Initialize database
3. Generate & load mock data
4. Print next steps

**Usage:**
```bash
python setup.py
```

**Output:**
- ✓ Database created
- ✓ 90 days of mock data
- ✓ Ready to run app

**Length:** ~100 lines

---

### 1️⃣0️⃣ requirements.txt
**What:** Python package dependencies  
**Purpose:** Reproducible environment setup  
**Contains:** 15 packages with versions
```
pandas==2.1.0
numpy==1.24.0
statsmodels==0.14.0
streamlit==1.27.0
plotly==5.17.0
... (11 more)
```

**Install:**
```bash
pip install -r requirements.txt
```

---

## 🔄 Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ 1. DATA COLLECTION                                          │
│    data_collector.py → AlertDataCollector → database.py    │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. STORAGE                                                  │
│    database.py → SQLite (alerts.db)                         │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. PREPROCESSING                                            │
│    preprocessor.py → Clean, Validate, Engineer Features    │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. ANALYSIS & FORECASTING                                   │
│    models.py → SARIMA Model → Forecast & Diagnostics       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. VISUALIZATION                                            │
│    app.py (Streamlit) → Interactive Dashboard              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 File Dependencies

```
app.py (Main)
├── database.py
├── data_collector.py
├── preprocessor.py
├── models.py
└── config.py

database.py
└── config.py

data_collector.py
├── database.py
└── config.py

preprocessor.py
└── config.py

models.py
└── config.py

setup.py
├── data_collector.py
├── database.py
└── config.py
```

**Key:** `config.py` is imported by all modules

---

## 📊 Line Count Summary

| File | Lines | Type | Purpose |
|------|-------|------|---------|
| app.py | ~700 | Dashboard | User interface |
| models.py | ~400 | ML | Forecasting |
| preprocessor.py | ~350 | Data | Cleaning |
| database.py | ~350 | DB | Storage |
| data_collector.py | ~200 | API | Data fetch |
| config.py | ~120 | Config | Settings |
| setup.py | ~100 | Script | Init |
| README.md | ~600 | Docs | Reference |
| QUICKSTART.md | ~200 | Docs | Guide |
| **TOTAL** | **~3,000** | | |

---

## 🔑 Key Concepts in Each File

### config.py
- Constants over hardcoded values
- Centralized configuration
- Easy to adjust parameters

### database.py
- SQLite context management
- CRUD pattern
- Data validation

### data_collector.py
- Mock data generation
- API integration point
- Batch operations

### preprocessor.py
- Data validation
- Feature engineering
- Anomaly detection
- Time series preparation

### models.py
- Statistical forecasting
- Model diagnostics
- Time series analysis

### app.py
- Multi-page Streamlit app
- Interactive charts
- Session state management

---

## 🧩 Extension Points (Phase 2+)

**Add new forecasting model:**
```python
# In models.py
class ProphetForecaster:
    def fit(self, ts_data):
        ...
    def forecast(self, periods):
        ...
```

**Add new data source:**
```python
# In data_collector.py
def _fetch_from_new_api(self):
    ...
```

**Add new analysis page:**
```python
# In app.py
def page_custom_analysis():
    ...
```

**Add new configuration:**
```python
# In config.py
NEW_PARAMETER = value
```

---

## ✅ Verification Checklist

After setup, verify these files exist:

- [ ] app.py (main dashboard)
- [ ] config.py (settings)
- [ ] database.py (storage)
- [ ] data_collector.py (data ingestion)
- [ ] preprocessor.py (cleaning)
- [ ] models.py (forecasting)
- [ ] setup.py (initialization)
- [ ] requirements.txt (dependencies)
- [ ] README.md (docs)
- [ ] QUICKSTART.md (guide)

---

## 📝 File Modification Guide

**Changing alert regions?** → Edit `config.py` REGIONS list

**Changing forecast period?** → Edit `config.py` FORECAST_PERIODS dict

**Changing model parameters?** → Edit `config.py` SARIMA_ORDER

**Adding new visualization?** → Add to `app.py` pages

**Changing anomaly threshold?** → Edit `config.py` ANOMALY_Z_THRESHOLD

**Adding new data source?** → Edit `data_collector.py`

---

## 🚀 Quick Navigation

**Just starting?** → Read QUICKSTART.md

**Want to understand flow?** → Read this file + README.md

**Need to modify code?** → Find the file above, read comments

**Adding features?** → Check "Extension Points" above

**Debugging?** → Check database.py + add print statements

---

**Remember:** Every file is documented with docstrings. Check function help with `help(function_name)` in Python!

