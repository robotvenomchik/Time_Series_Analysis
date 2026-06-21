# Kyiv Air Raid Alert Analysis

**Time Series Analysis project** — interactive dashboard for exploring and forecasting air raid alert frequency in Kyiv using real public data (since February 24, 2022).

---

## What this project does

- Collects **real alert history** from [kyiv.digital](https://kyiv.digital/storage/air-alert/stats.html) (web scraping, no API key)
- Stores data in a local **SQLite** database
- Shows **interactive charts** (daily trends, hourly patterns, heatmaps, yearly stats)
- Provides a **simple forecast** of future daily alert counts based on recent averages and weekday patterns
- Runs as a **Streamlit web dashboard** in the browser

---

## Requirements

| Item | Details |
|------|---------|
| **Python** | 3.10 or newer (tested with **3.13.4**) |
| **OS** | Windows, macOS, or Linux |
| **Internet** | Required for the first data download |
| **Disk space** | ~500 MB (virtual environment + database) |

No API keys or paid services are needed.

---

## Quick start (step by step)

### 1. Get the project files

Download or clone the project folder, then open a terminal in that folder:

```text
Time_Series_Analysis/
```

### 2. Create a virtual environment

**Windows (PowerShell or CMD):**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

You should see `(.venv)` at the start of your terminal prompt.

### 3. Install dependencies

All packages are pinned in `requirements.txt` (frozen from a working environment):

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Installation may take a few minutes.

### 4. Start the dashboard

```bash
streamlit run app.py
```

The app opens automatically in your browser at:

**http://localhost:8501**

If it does not open, copy that address into your browser manually.

### 5. Load data (first run only)

1. In the **sidebar**, click **"Fetch Data from kyiv.digital"**
2. Wait until you see a success message (e.g. `Loaded 2,000+ alerts`)
3. Use the navigation in the sidebar to explore the pages

> **Note:** The database file is created automatically at `data/alerts.db`. You only need to fetch data once; later runs use the saved database. Click **Fetch** again to refresh with the latest alerts.

---

## Dashboard pages

| Page | Description |
|------|-------------|
| **Dashboard** | Live status banner, daily alert trend, hourly/day-of-week charts, duration distribution |
| **Forecast** | Simple forward-looking estimate of daily alert counts (7 / 14 / 30 days) |
| **Analysis** | Yearly and monthly breakdowns, hour × day heatmap, top longest alerts, decomposition |
| **Data** | Database stats, data quality metrics, raw record preview |

---

## Project structure

```text
Time_Series_Analysis/
├── app.py                 # Main Streamlit dashboard (entry point)
├── config.py              # Paths, URLs, forecast settings
├── database.py            # SQLite database layer
├── data_collector.py      # Orchestrates scraping and storage
├── real_data_scraper.py   # Scrapes kyiv.digital HTML table
├── preprocessor.py        # Data cleaning helpers
├── models.py              # Forecast algorithm and analysis tools
├── requirements.txt       # Frozen Python dependencies
├── README.md              # This file
│
├── data/                  # Created on first run
│   └── alerts.db          # SQLite database with alert records
│
├── models/                # Created on first run (saved model artifacts)
└── logs/                  # Created on first run
```

---

## How forecasting works

The **Forecast** page uses a transparent algorithm (no machine-learning training):

1. **Recent level** — average alerts over the last 7 days  
2. **Long-term level** — average over the last 30 days  
3. **Baseline** — `70% × recent + 30% × long-term`  
4. **Weekday adjustment** — scale by historical pattern for that day of the week  
5. **Range** — typical low/high based on past variation  

This is an **estimate for educational analysis**, not a prediction of real-world events.

---

## Data source

| Field | Value |
|-------|-------|
| **Source** | [kyiv.digital — Air Alert Statistics](https://kyiv.digital/storage/air-alert/stats.html) |
| **Region** | Kyiv |
| **Period** | From February 24, 2022 to present |
| **Method** | HTML table scraping (`requests` + `BeautifulSoup`) |
| **Storage** | SQLite (`data/alerts.db`) |

---

## Troubleshooting

### `streamlit` is not recognized

Make sure the virtual environment is activated, then run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

### Empty dashboard / "No Data in Database"

Click **"Fetch Data from kyiv.digital"** in the sidebar. An internet connection is required.

### Fetch fails

- Check your internet connection  
- Open https://kyiv.digital/storage/air-alert/stats.html in a browser — the site must be reachable  
- Try clicking **Fetch** again after a minute  

### Port already in use

Run on a different port:

```bash
streamlit run app.py --server.port 8502
```

Then open http://localhost:8502

### After code changes, the app behaves oddly

Stop the app (`Ctrl+C` in the terminal) and start it again:

```bash
streamlit run app.py
```

---

## Main Python libraries

| Library | Purpose |
|---------|---------|
| **streamlit** | Web dashboard |
| **pandas** | Data processing |
| **plotly** | Interactive charts |
| **statsmodels** | Time series decomposition (Analysis page) |
| **scikit-learn** | Metrics utilities |
| **beautifulsoup4**, **lxml** | Web scraping |
| **requests** | HTTP requests |
| **SQLAlchemy** | Database utilities |

Full pinned versions are in `requirements.txt`.

---

## Stopping the application

In the terminal where Streamlit is running, press:

```text
Ctrl + C
```

---

## License & academic use

This project is intended for **educational time series analysis**. Data is collected from publicly available sources. Use forecasts and statistics for learning and research only.

---

*Kyiv Air Raid Alert Analysis — Time Series Analysis coursework*
