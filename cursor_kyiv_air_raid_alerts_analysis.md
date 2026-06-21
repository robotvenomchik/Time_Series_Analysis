# Kyiv air raid alerts analysis
_Exported on 6/21/2026 at 13:05:26 GMT+3 from Cursor (2.6.20)_

---

**User**

 Deep Analysis — Kyiv Air Raid Alerts
All data since Feb 24, 2022

📅 Alerts by Year
TypeError: plotly.graph_objs._figure.Figure.update_layout() got multiple values for keyword argument 'xaxis'
Traceback:
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\exec_code.py", line 129, in exec_func_with_error_handling
    result = func()
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\script_runner.py", line 789, in code_to_exec
    exec(code, module.__dict__)  # noqa: S102
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 895, in <module>
    main()
    ~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 889, in main
    page_analysis()
    ~~~~~~~~~~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 679, in page_analysis
    fig_yr.update_layout(**CHART_LAYOUT, height=300,
    ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                         xaxis=dict(**CHART_LAYOUT["xaxis"], title="Year"),
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                         yaxis=dict(**CHART_LAYOUT["yaxis"], title="Alert Count"),
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                         showlegend=False, title="Total Alerts per Year")
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^


📈 Alert Frequency Forecast — Kyiv
ARIMA/SARIMA time series forecasting based on real historical data

sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread. The object was created in thread id 26612 and this is thread id 7064.
Traceback:
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\exec_code.py", line 129, in exec_func_with_error_handling
    result = func()
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\script_runner.py", line 789, in code_to_exec
    exec(code, module.__dict__)  # noqa: S102
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 895, in <module>
    main()
    ~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 887, in main
    page_forecast()
    ~~~~~~~~~~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 537, in page_forecast
    df = load_data_days(days_window)
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 280, in __call__
    return self._get_or_create_cached_value(args, kwargs, spinner_message)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 325, in _get_or_create_cached_value
    return self._handle_cache_miss(cache, value_key, func_args, func_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 384, in _handle_cache_miss
    computed_value = self._info.func(*func_args, **func_kwargs)
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 237, in load_data_days
    df = db.get_alerts(days=days, region="Kyiv")
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\database.py", line 211, in get_alerts
    df = pd.read_sql_query(query, self.conn, params=params)
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\pandas\io\sql.py", line 497, in read_sql_query
    return pandas_sql.read_query(
           ~~~~~~~~~~~~~~~~~~~~~^
        sql,
        ^^^^
    ...<6 lines>...
        dtype_backend=dtype_backend,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\pandas\io\sql.py", line 2766, in read_query
    cursor = self.execute(sql, params)
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\pandas\io\sql.py", line 2700, in execute

---

**Cursor**

Investigating both errors in the codebase to identify root causes and plan fixes.


Both errors have clear root causes. Creating a fix plan.


---

**User**

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

---

**Cursor**

Implementing the plan: starting with the chart layout helper, then the SQLite threading fix.


Verifying fixes with a quick test script:


Both errors are fixed. Summary of changes:

### 1. Plotly layout (`TypeError: multiple values for 'xaxis'`)

Added `chart_layout()` in [`app.py`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py) to merge `CHART_LAYOUT` with overrides without duplicate kwargs. All 10 `update_layout` call sites now use it, including the broken ones on Deep Analysis (Alerts by Year), Dashboard, and Forecast pages.

### 2. SQLite threading (`ProgrammingError`)

In [`database.py`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\database.py):
- Extracted query logic into `_read_alerts()`
- Added `fetch_alerts()` — opens a short-lived connection per call (thread-safe)
- Added `fetch_total_count()` — same pattern for counts

In [`app.py`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py):
- `load_all_data()` and `load_data_days()` now use `AlertDatabase.fetch_alerts()` instead of the cached `init_db()` connection
- `get_db_count()` uses `fetch_total_count()`
- `init_db()` is still used for write paths (data fetch button)

### Verification

Tests passed:
- `chart_layout()` merges axis titles correctly
- `fetch_alerts()` works from a background thread (no SQLite thread error)
- `load_all_data()`, `load_data_days()`, and Plotly `update_layout(**chart_layout(...))` all work

Restart the Streamlit app (`streamlit run app.py`) and open **Deep Analysis** and **Forecast** to confirm in the browser.

---

**User**

🔔 Kyiv Air Raid Alerts — Live Dashboard
Historical data from kyiv.digital · Since Feb 24, 2022

AttributeError: type object 'AlertDatabase' has no attribute 'fetch_alerts'
Traceback:
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\exec_code.py", line 129, in exec_func_with_error_handling
    result = func()
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\scriptrunner\script_runner.py", line 789, in code_to_exec
    exec(code, module.__dict__)  # noqa: S102
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 914, in <module>
    main()
    ~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 904, in main
    page_dashboard()
    ~~~~~~~~~~~~~~^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 395, in page_dashboard
    df_all = load_all_data()
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 280, in __call__
    return self._get_or_create_cached_value(args, kwargs, spinner_message)
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 325, in _get_or_create_cached_value
    return self._handle_cache_miss(cache, value_key, func_args, func_kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\.venv\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 384, in _handle_cache_miss
    computed_value = self._info.func(*func_args, **func_kwargs)
File "C:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\app.py", line 251, in load_all_data
    return AlertDatabase.fetch_alerts(days=0, region="Kyiv")

---

**Cursor**

Checking whether `fetch_alerts` exists in `database.py` and how `app.py` calls it.


The code on disk is correct; Streamlit likely kept a stale `database` module after `app.py` was updated. Adding module-level exports and lazy imports so reloads pick up the new API.


Adding a startup reload so Streamlit hot-reload picks up `database.py` changes:


The `fetch_alerts` method was already in [`database.py`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\database.py) — Streamlit had a **stale cached copy** of the `database` module from before that change, while `app.py` was already calling the new API.

### What I changed

1. **Module-level helpers** in `database.py`: `fetch_alerts()` and `fetch_total_count()` (same pattern as `get_db()`).
2. **`importlib.reload(database)`** at the top of `app.py` so Streamlit hot-reload always picks up the latest `database.py`.
3. **`app.py`** now imports and uses `fetch_alerts` / `fetch_total_count` directly.

### What you should do

**Restart the Streamlit server** (stop it in the terminal and run `streamlit run app.py` again), or use **Rerun** in the browser — the reload fix should apply on the next script run.

The dashboard should load without the `AttributeError` after that.

---

**User**

📈 Alert Frequency Forecast — Kyiv
ARIMA/SARIMA time series forecasting based on real historical data

Model failed to generate forecast.

what can we do?

---

**Cursor**

Investigating why the forecast model fails — tracing the forecast pipeline from the UI through data prep and model fitting.


The forecast page never trains the model before calling `get_forecast()`. Verifying and fixing.


Root cause: `get_forecast()` is called without training the model first. Fixing the pipeline and improving error handling.


The forecast was failing because **the model was never trained**.

### Root cause

In `page_forecast()`, the app did this:

```python
pipeline = ForecastingPipeline(daily["alert_count"])
forecast_df = pipeline.get_forecast(periods=...)
```

But `get_forecast()` only called `forecast()` on an **unfitted** model. Training only happened in `run_full_analysis()`, which the forecast page never calls. So `fitted_model` stayed `None` and you got "Model failed to generate forecast."

### Fix applied

1. **`models.py`** — `ForecastingPipeline.get_forecast()` now calls `fit()` automatically if the model isn't trained yet.
2. **`models.py`** — Replaced Unicode symbols (`✓`, `✗`, `⚠`) in print statements with ASCII (`[OK]`, `[ERROR]`, `[WARN]`) to avoid Windows encoding issues that could falsely mark training as failed.
3. **`app.py`** — Clearer error message if training still fails; removed duplicate imports.

### What to do

Restart or rerun the Streamlit app and open **Forecast** again. With the default 180-day training window, you should see:
- Forecast metrics (total, peak day, daily average)
- Chart with historical data + forecast line + confidence band
- Forecast table

If it still fails with a very short window (e.g. 30 days), try increasing **Training window** in the sidebar — SARIMA with weekly seasonality works better with more data.

---

**User**

📈 Alert Frequency Forecast — Kyiv
ARIMA/SARIMA time series forecasting based on real historical data

Model failed to generate forecast. Try increasing the training window or check the terminal for SARIMA errors.

can we just make it not that complecated??
can we define it like an algorythm , idk

---

**Cursor**

Simplifying forecasting to a straightforward algorithm that's easier to understand and more reliable. Reviewing the current setup first.


Replacing SARIMA with a simple, explainable moving-average + weekday-seasonality algorithm.


Replaced SARIMA with a **simple, explicit algorithm** that always runs — no model training, no statsmodels fitting.

### The algorithm

For each future day:

1. **Recent level** — average alerts over the last 7 days  
2. **Long-term level** — average over the last 30 days  
3. **Baseline** — `70% × recent + 30% × long-term`  
4. **Weekday adjustment** — scale by how that weekday (Mon–Sun) usually behaves in history  
5. **Range** — forecast ± typical variation for that weekday  

### What changed

- **`models.py`** — new `SimpleAlertForecaster` class; `ForecastingPipeline` uses it instead of SARIMA  
- **`app.py`** — updated copy, “How the forecast works” expander, min history reduced to 7 days, spinner says “Computing forecast…”

### What you’ll see

Restart/rerun Streamlit and open **Forecast**. You should get metrics, a chart, and a table right away. The expander on the page explains the logic step by step.

This is a **rough estimate** based on past patterns — not a prediction of real attacks. SARIMA code is still in `models.py` if you want it later, but the dashboard no longer uses it.

---

**User**

📈 Alert Frequency Forecast — Kyiv
Simple forecast based on recent daily alert patterns

How the forecast works

Simple algorithm (no ML training):

Recent level — average alerts over the last 7 days
Long-term level — average over the last 30 days
Baseline — 70% × recent + 30% × long-term
Weekday pattern — adjust up/down based on how that weekday usually behaves (Mon–Sun)
Range — typical low/high = forecast ± historical variation for that weekday
This is a rough estimate, not a guarantee. Alert activity depends on real-world events.

Could not compute forecast. Try a longer history window.

---

**Cursor**

Tracing why the forecast still fails on the live app path.


Stale Streamlit module cache is still serving the old SARIMA pipeline (returns `None`). Reloading `models` and calling the forecast function directly.


The forecast logic was fine — Streamlit was still using a **cached old version** of `models.py` with the SARIMA pipeline. That old code returned `None` when training failed, which produced the generic error you saw.

### Fixes applied

1. **`importlib.reload(models)`** in `app.py` (same pattern as `database`) so hot-reload picks up the latest code.
2. **Direct call** to `forecast_daily_alerts()` — no `ForecastingPipeline` wrapper, fewer moving parts.
3. **Clearer error** if something still fails (shows how many days of history were loaded).

### What you should do

**Restart Streamlit** (stop the terminal process, then `streamlit run app.py` again), or click **Rerun** in the browser.

The Forecast page should show metrics, chart, and table immediately. The algorithm is pure math on your daily counts — no training step that can silently fail.

---

**User**

make new readme file with all neceseryy instruction to launch the project
I will need to send it to my teacher
freeze all the req also in file please

---

**Cursor**

Exploring the project structure and dependencies to draft the README and requirements file.


Writing an updated README and freezing dependencies from the working virtual environment.


Created two files ready to send to your teacher:

### [`README.md`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\README.md)
A new, up-to-date guide that includes:
- Project overview and what it does
- System requirements (Python 3.10+, tested on 3.13.4)
- Step-by-step setup for **Windows** and **macOS/Linux**
- How to install deps and run `streamlit run app.py`
- First-run instructions (**Fetch Data from kyiv.digital**)
- Description of all 4 dashboard pages
- Project folder structure
- How the forecast algorithm works
- Data source attribution
- Troubleshooting section

### [`requirements.txt`](c:\Users\Kyrylo\PycharmProjects\Time_Series_Analysis\requirements.txt)
Full **`pip freeze`** from your working `.venv` (all 69 packages with exact versions), including:
- `streamlit==1.58.0`
- `pandas==3.0.3`
- `plotly==6.8.0`
- `beautifulsoup4==4.15.0`
- etc.

### What your teacher needs to do

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
streamlit run app.py
```

Then click **Fetch Data from kyiv.digital** in the sidebar.

If you want, I can also add your name, group number, or university to the README header.

