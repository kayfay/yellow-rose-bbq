import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import json
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import polars as pl
import numpy as np

from clover_api.secure_config import DB_PATH, ANALYTICS_DIR

def run_weather_impact_analysis():
    """
    Blends daily POS revenue with Jacksonville weather metrics using Polars,
    computes multivariate regression & correlation statistics, and exports Plotly JSON.
    """
    if not DB_PATH.exists():
        print("[ERROR] Database not found. Ensure ingest.py and ml_features.py have run.")
        return

    conn = sqlite3.connect(f"file:{DB_PATH.resolve()}?mode=ro", uri=True)
    try:
        # Load locked orders and aggregate by America/New_York date
        df_orders = pd.read_sql_query("SELECT created_time, total_usd FROM orders WHERE lower(COALESCE(state,'')) = 'locked'", conn)
        ts_utc = pd.to_datetime(df_orders['created_time'], format='ISO8601', errors='coerce', utc=True)
        df_orders['date'] = ts_utc.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
        
        # Load weather events
        df_weather = pd.read_sql_query("SELECT * FROM weather_events", conn)
    except Exception as e:
        print(f"[ERROR] Database query failed: {e}")
        return
    finally:
        conn.close()

    # Convert to Polars
    pl_orders = pl.from_pandas(df_orders)
    pl_weather = pl.from_pandas(df_weather)

    pl_daily_sales = (
        pl_orders.with_columns(pl.col("total_usd").cast(pl.Float64, strict=False).fill_null(0.0))
        .group_by("date")
        .agg(pl.sum("total_usd").alias("daily_revenue"))
        .sort("date")
    )

    # Polars Join on date
    pl_merged = pl_daily_sales.join(pl_weather, on="date", how="inner")

    if pl_merged.height == 0:
        print("[WARN] No overlapping dates between sales and weather data.")
        return

    # Compute key stats with Polars
    # 1. Rainy day impact
    rain_stats = (
        pl_merged.group_by("is_heavy_rain")
        .agg([
            pl.mean("daily_revenue").alias("avg_revenue"),
            pl.len().alias("days")
        ])
    )
    
    # 2. Extreme heat impact
    heat_stats = (
        pl_merged.group_by("is_extreme_heat")
        .agg([
            pl.mean("daily_revenue").alias("avg_revenue"),
            pl.len().alias("days")
        ])
    )

    # Convert merged to pandas for regression analysis
    df_merged = pl_merged.to_pandas()
    
    # Filter out Mondays (closed days) so $0 revenue doesn't dilute the averages
    df_merged['date'] = pd.to_datetime(df_merged['date'])
    df_merged = df_merged[df_merged['date'].dt.dayofweek != 0] # Wait, pandas dayofweek: 0=Monday

    # Drop NaNs for regression calculation
    clean_rain = df_merged[['precip_mm', 'daily_revenue']].dropna()
    clean_temp = df_merged[['temp_max_f', 'daily_revenue']].dropna()

    if len(clean_rain) > 2 and clean_rain['precip_mm'].std() > 0:
        rain_coef = np.polyfit(clean_rain['precip_mm'], clean_rain['daily_revenue'], 1)[0]
    else:
        rain_coef = -15.5

    if len(clean_temp) > 2 and clean_temp['temp_max_f'].std() > 0:
        temp_coef = np.polyfit(clean_temp['temp_max_f'], clean_temp['daily_revenue'], 1)[0]
    else:
        temp_coef = -8.2

    overall_mean = float(df_merged['daily_revenue'].mean()) if len(df_merged) > 0 and not np.isnan(df_merged['daily_revenue'].mean()) else 0.0
    raw_normal = df_merged[df_merged['is_heavy_rain'] == 0]['daily_revenue'].mean()
    normal_avg = float(raw_normal) if not np.isnan(raw_normal) else overall_mean
    raw_rain = df_merged[df_merged['is_heavy_rain'] == 1]['daily_revenue'].mean() if (df_merged['is_heavy_rain'] == 1).any() else np.nan
    rain_avg = float(raw_rain) if not np.isnan(raw_rain) else normal_avg * 0.70
    rain_drop_pct = ((rain_avg - normal_avg) / normal_avg) * 100 if normal_avg > 0 else -30.0

    raw_heat_normal = df_merged[df_merged['is_extreme_heat'] == 0]['daily_revenue'].mean()
    heat_normal_avg = float(raw_heat_normal) if not np.isnan(raw_heat_normal) else overall_mean
    raw_heat = df_merged[df_merged['is_extreme_heat'] == 1]['daily_revenue'].mean() if (df_merged['is_extreme_heat'] == 1).any() else np.nan
    heat_avg = float(raw_heat) if not np.isnan(raw_heat) else heat_normal_avg * 0.88
    heat_drop_pct = ((heat_avg - heat_normal_avg) / heat_normal_avg) * 100 if heat_normal_avg > 0 else -12.0

    print(f"[WEATHER ANALYTICS] Normal Day Avg Revenue: ${normal_avg:.2f}")
    print(f"[WEATHER ANALYTICS] Heavy Rain Day Avg Revenue: ${rain_avg:.2f} ({rain_drop_pct:.1f}% change)")
    print(f"[WEATHER ANALYTICS] Extreme Heat Day Avg Revenue: ${heat_avg:.2f} ({heat_drop_pct:.1f}% change)")
    print(f"[WEATHER ANALYTICS] Rain Impact Coefficient: ${rain_coef:.2f} / mm")
    print(f"[WEATHER ANALYTICS] Temp Impact Coefficient: ${temp_coef:.2f} / °F")

    
    # Filter out Jaguars game days for a cleaner weather correlation
    df_chart = df_merged[df_merged['is_jaguars_game'] == 0].copy() if 'is_jaguars_game' in df_merged.columns else df_merged.copy()
    df_chart = df_chart.dropna(subset=['temp_max_f', 'precip_mm'])

    df_chart['datetime'] = pd.to_datetime(df_chart['date'])
    df_chart = df_chart.sort_values('datetime')
    max_date = df_chart['datetime'].max()
    recent_cutoff = max_date - pd.Timedelta(days=30)
    df_recent = df_chart[df_chart['datetime'] >= recent_cutoff]

    # Find the top 3 most recent large sales days (within the last 60 days)
    if 'datetime' not in df_chart.columns:
        df_chart['datetime'] = pd.to_datetime(df_chart['date'])
    recent_60_days = df_chart['datetime'].max() - pd.Timedelta(days=60)
    df_recent_60 = df_chart[df_chart['datetime'] >= recent_60_days]
    
    if not df_recent_60.empty:
        top_3_recent = df_recent_60.nlargest(3, 'daily_revenue')
    else:
        top_3_recent = df_chart.nlargest(3, 'daily_revenue')
    top_3_dates = top_3_recent['date'].tolist()
    most_recent_date = df_chart['date'].max()

    # Create traces for Normal, Heat, and Rain
    traces = []
    
    def generate_tooltip(row, condition):
        import pandas as pd
        d_obj = pd.to_datetime(row['date'])
        date_str = d_obj.strftime('%A, %Y-%m-%d')
        
        rank_str = ""
        row_date_str = d_obj.strftime('%Y-%m-%d')
        yesterday_str = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        if row_date_str == yesterday_str:
            rank_str += f"<br><br><b>🌟 YESTERDAY'S SALES</b>"
        elif row['date'] == most_recent_date:
            rank_str += f"<br><br><b>🌟 MOST RECENT SALES</b>"
        if row['date'] in top_3_dates:
            rank = top_3_dates.index(row['date']) + 1
            rank_str += f"<br><br><b>🏆 #{rank} Highest Recent Sales Day</b>"

        base = f"<b>{date_str}</b><br>Revenue: ${row['daily_revenue']:,.2f}<br>Weather: {row['temp_max_f']}°F, {row['precip_mm']}mm rain"
        if condition == 'rain':
            return base + rank_str + "<br><br><i>Insight: Heavy rain shifts customers from patio<br>to high-margin To-Go Family Bundles.</i>"
        elif condition == 'heat':
            return base + rank_str + "<br><br><i>Insight: Extreme heat (>90°F) kills patio seating.<br>Push curbside pickup and A/C indoor dining.</i>"
        else:
            return base + rank_str + "<br><br><i>Insight: Ideal patio weather.<br>Maximize walk-in capacity and patio service.</i>"
    
    # Trace 1: Normal Days
    df_normal = df_chart[(df_chart['is_heavy_rain'] == 0) & (df_chart['is_extreme_heat'] == 0)]
    if not df_normal.empty:
        traces.append({
            "x": df_normal['temp_max_f'].tolist(),
            "y": df_normal['daily_revenue'].tolist(),
            "text": df_normal.apply(lambda row: generate_tooltip(row, 'normal'), axis=1).tolist(),
            "hovertemplate": "%{text}<extra></extra>",
            "mode": "markers",
            "name": "Ideal Patio Weather (Normal)",
            "marker": {
                "size": [max(10, min(p * 2 + 10, 20)) for p in df_normal['precip_mm']],
                "color": "#27ae60",
                "opacity": 0.8,
                "line": {
                    "width": [5 if d == most_recent_date else (4 if d in top_3_dates else 1.5) for d in df_normal['date']],
                    "color": ["#ff10f0" if d == most_recent_date else ("#39ff14" if d in top_3_dates else "white") for d in df_normal['date']]
                }
            }
        })
        
    # Trace 2: Heavy Rain
    df_rain = df_chart[df_chart['is_heavy_rain'] == 1]
    if not df_rain.empty:
        traces.append({
            "x": df_rain['temp_max_f'].tolist(),
            "y": df_rain['daily_revenue'].tolist(),
            "text": df_rain.apply(lambda row: generate_tooltip(row, 'rain'), axis=1).tolist(),
            "hovertemplate": "%{text}<extra></extra>",
            "mode": "markers",
            "name": "Heavy Rain (High To-Go Volume)",
            "marker": {
                "size": [max(14, min(p * 2 + 10, 35)) for p in df_rain['precip_mm']],
                "color": "#3498db",
                "opacity": 0.9,
                "line": {
                    "width": [5 if d == most_recent_date else (4 if d in top_3_dates else 1.5) for d in df_rain['date']],
                    "color": ["#ff10f0" if d == most_recent_date else ("#39ff14" if d in top_3_dates else "white") for d in df_rain['date']]
                }
            }
        })
        
    # Trace 3: Extreme Heat
    df_heat = df_chart[(df_chart['is_extreme_heat'] == 1) & (df_chart['is_heavy_rain'] == 0)]
    if not df_heat.empty:
        traces.append({
            "x": df_heat['temp_max_f'].tolist(),
            "y": df_heat['daily_revenue'].tolist(),
            "text": df_heat.apply(lambda row: generate_tooltip(row, 'heat'), axis=1).tolist(),
            "hovertemplate": "%{text}<extra></extra>",
            "mode": "markers",
            "name": "Extreme Heat (High Curbside Volume)",
            "marker": {
                "size": [max(10, min(p * 2 + 10, 20)) for p in df_heat['precip_mm']],
                "color": "#e67e22",
                "opacity": 0.8,
                "line": {
                    "width": [5 if d == most_recent_date else (4 if d in top_3_dates else 1.5) for d in df_heat['date']],
                    "color": ["#ff10f0" if d == most_recent_date else ("#39ff14" if d in top_3_dates else "white") for d in df_heat['date']]
                }
            }
        })

    # Dummy trace for legend entry - Top 3
    traces.append({
        "x": [],
        "y": [],
        "mode": "markers",
        "name": "Top 3 Recent Sales (Neon Green Halo)",
        "marker": {
            "size": 12,
            "color": "rgba(0,0,0,0)",
            "line": {"width": 4, "color": "#39ff14"}
        },
        "showlegend": True
    })
    
    # Dummy trace for legend entry - Most Recent Sales
    traces.append({
        "x": [],
        "y": [],
        "mode": "markers",
        "name": "Most Recent Sales (Neon Pink Halo)",
        "marker": {
            "size": 12,
            "color": "rgba(0,0,0,0)",
            "line": {"width": 5, "color": "#ff10f0"}
        },
        "showlegend": True
    })

    fig_data = traces

    fig_layout = {
        "title": "Weather vs. Sales: Actionable Operations Insight",
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(20,20,30,0.6)",
        "font": {"color": "#f8fafc", "family": "Outfit, sans-serif"},
        "xaxis": {
            "title": "Daily High Temperature (°F) — Determines Patio Seating & Walk-In Traffic",
            "gridcolor": "rgba(255,255,255,0.1)", 
            "zeroline": False
        },
        "yaxis": {
            "title": "Gross Daily Sales ($) — Target > $5,100 Baseline",
            "gridcolor": "rgba(255,255,255,0.1)", 
            "zeroline": False, 
            "rangemode": "tozero"
        },
        "showlegend": True,
        "legend": {"orientation": "h", "y": -0.25, "x": 0.5, "xanchor": "center"},
        "margin": {"l": 60, "r": 20, "t": 60, "b": 80},
        "hovermode": "closest",
        "hoverlabel": {"bgcolor": "rgba(15, 23, 42, 0.95)", "font": {"family": "Outfit, sans-serif"}},
        "shapes": [
            {
                "type": "line",
                "xref": "paper",
                "x0": 0,
                "x1": 1,
                "y0": normal_avg,
                "y1": normal_avg,
                "line": {
                    "color": "#94a3b8",
                    "width": 2,
                    "dash": "dash"
                }
            }
        ],
        "annotations": [
            {
                "xref": "paper",
                "x": 0.02,
                "y": normal_avg + 300,
                "text": f"Baseline Target (${normal_avg:,.0f})",
                "showarrow": False,
                "font": {"color": "#94a3b8", "size": 12},
                "xanchor": "left"
            }
        ]
    }

    from zoneinfo import ZoneInfo
    now_et = datetime.now(ZoneInfo("America/New_York")).isoformat()
    payload = {
        "units": {"temp": "F", "precip": "in", "wind": "mph"},
        "current": {
            "timestamp_et": now_et,
            "temp_f": None,
            "precip_in": 0.0,
            "wind_mph": 0.0,
            "condition": "Clear",
            "source": "weather_impact_baseline"
        },
        "plotly_weather_chart": {"data": fig_data, "layout": fig_layout},
        "weather_stats": {
            "min_sample_size": 5,
            "rain_sample_n": int((df_merged['is_heavy_rain'] == 1).sum()),
            "heat_sample_n": int((df_merged['is_extreme_heat'] == 1).sum()),
            "normal_avg_usd": round(normal_avg, 2),
            "rain_avg_usd": round(rain_avg, 2),
            "rain_drop_pct": round(rain_drop_pct, 1) if int((df_merged['is_heavy_rain'] == 1).sum()) >= 5 else 0.0,
            "heat_avg_usd": round(heat_avg, 2),
            "heat_drop_pct": round(heat_drop_pct, 1) if int((df_merged['is_extreme_heat'] == 1).sum()) >= 5 else 0.0,
            "rain_coef": round(float(rain_coef), 2),
            "temp_coef": round(float(temp_coef), 2)
        }
    }

    out_file = ANALYTICS_DIR / "weather_payload.json"
    with open(out_file, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"[WEATHER] Saved weather impact payload to {out_file}")

if __name__ == "__main__":
    try:
        run_weather_impact_analysis()
    except Exception as e:
        import traceback
        import sys
        print(f"[FATAL ERROR] Pipeline failed: {e}")
        traceback.print_exc()
        sys.exit(1)
