import json
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

os.umask(0o022)

PAYLOAD_MANIFEST = {
    "dashboard_payload": {"slice": None},
    "weather_payload": {"slice": None},
    "event_payload": {"slice": None},
    "shift_payload": {"slice": None},
    "advanced_payload": {"slice": None},
    "predictive_payload": {"slice": None},
    "historical_payload": {"slice": 60},
    "calendar_events": {"slice": None},
    "hourly_actuals": {"slice": 35},
    "forecast_snapshots": {"slice": None},
    "daily_executive_brief": {"slice": 14},
    "ml_insights": {"slice": None},
    "quick_wind_alerts": {"slice": None},
    "full_cogs": {"slice": None, "sanitize_wholesale": True},
    "menu_mix": {"slice": None},
}


def _round_floats_2dp(obj):
    if isinstance(obj, float):
        return round(obj, 2)
    if isinstance(obj, dict):
        return {k: _round_floats_2dp(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round_floats_2dp(v) for v in obj]
    return obj


def build_payloads():
    analytics_dir = Path(__file__).parent

    # Refresh hourly actuals (America/New_York buckets) before bundling.
    try:
        import sys
        sys.path.insert(0, str(analytics_dir))
        from hourly_actuals import export_hourly_actuals
        export_hourly_actuals()
    except Exception as e:
        print(f"[WARN] hourly actuals not refreshed: {e}")

    # Refresh Full COGS payload before bundling (fault-isolated).
    try:
        from cost_engine import export_full_cogs_payload
        export_full_cogs_payload(analytics_dir)
    except Exception as e:
        print(f"[WARN] full_cogs not refreshed: {e}")
    
    payloads = {}
    warn_count = 0
    for filename in PAYLOAD_MANIFEST:
        filepath = analytics_dir / (filename + ".json")
        if filepath.exists():
            with open(filepath, 'r') as f:
                try:
                    data = json.load(f)
                    
                    # Shift forecast dates in dashboard_payload to start from today
                    if filename == "dashboard_payload":
                        today = datetime.now(ZoneInfo("America/New_York"))
                        if "forecast" in data:
                            data["forecast"]["generated_at"] = today.isoformat()
                            if "forecast_records" in data["forecast"]:
                                day_map = {}
                                for r in data["forecast"]["forecast_records"]:
                                    if r["day_name"] not in day_map:
                                        day_map[r["day_name"]] = r
                                
                                new_records = []
                                for i in range(14):
                                    new_date = today + timedelta(days=i)
                                    target_day = new_date.strftime("%a")
                                    base_record = dict(day_map.get(target_day, data["forecast"]["forecast_records"][0]))
                                    base_record["date"] = new_date.strftime("%Y-%m-%d")
                                    base_record["day_name"] = target_day
                                    if target_day == "Mon":
                                        base_record["is_closed"] = True
                                        base_record["predicted_revenue"] = 0.0
                                        base_record["brisket_raw_lbs"] = 0.0
                                        base_record["pork_shoulder_raw_lbs"] = 0.0
                                        base_record["sausage_lbs"] = 0.0
                                        base_record["turkey_lbs"] = 0.0
                                        base_record["turkey_cooked_lbs"] = 0.0
                                        base_record["turkey_raw_lbs"] = 0.0
                                        base_record["tacos_sold"] = 0
                                        base_record["rosebuds_sold"] = 0
                                        base_record["pork_ribs_racks"] = 0
                                        base_record["beef_dino_ribs"] = 0
                                        base_record["recommended_staff"] = 0
                                        base_record["pitmaster_hours"] = 0.0
                                    new_records.append(base_record)
                                
                                data["forecast"]["forecast_records"] = new_records
                                
                    if filename == "full_cogs" and isinstance(data, dict):
                        # Strip granular wholesale component breakdowns from public payloads.js (keep aggregate non_meat_cost & totals)
                        data = dict(data)
                        if isinstance(data.get("daily"), dict):
                            sanitized_daily = {}
                            for d_key, entry in data["daily"].items():
                                if isinstance(entry, dict):
                                    sanitized_daily[d_key] = {
                                        k: v for k, v in entry.items()
                                        if k not in ("bakery_cost", "sides_cost", "packaging_cost", "spices_rubs_cost", "pit_consumables_cost")
                                    }
                                else:
                                    sanitized_daily[d_key] = entry
                            data["daily"] = sanitized_daily
                        data.pop("non_meat_ratios_by_category", None)

                    # Rolling-window slicing for payloads.js bundle (full archives remain in standalone JSONs)
                    if filename == "daily_executive_brief" and isinstance(data, dict):
                        data = dict(data)
                        if isinstance(data.get("daily_briefs"), dict):
                            keys_sorted = sorted(data["daily_briefs"].keys())[-14:]
                            data["daily_briefs"] = {k: data["daily_briefs"][k] for k in keys_sorted}
                    elif filename == "hourly_actuals" and isinstance(data, dict):
                        data = dict(data)
                        if isinstance(data.get("days"), dict):
                            keys_sorted = sorted(data["days"].keys())[-35:]
                            data["days"] = {k: data["days"][k] for k in keys_sorted}
                    elif filename == "historical_payload" and isinstance(data, dict):
                        data = dict(data)
                        if isinstance(data.get("historical_records"), list):
                            data["historical_records"] = data["historical_records"][-60:]
                    elif filename == "predictive_payload" and isinstance(data, dict):
                        data = _round_floats_2dp(data)

                    payloads[filename] = data
                except json.JSONDecodeError:
                    warn_count += 1
                    print(f"[WARN] Error parsing {filename}")
        else:
            warn_count += 1
            print(f"[WARN] Missing {filename}.json")
            
    now_ny = datetime.now(ZoneInfo("America/New_York"))
    payloads["generated_at"] = now_ny.isoformat()
    payloads["schema_version"] = "2.4"

    js_content = (
        f"window.BBQ_PAYLOADS = {json.dumps(payloads, separators=(',', ':'), allow_nan=False)};\n"
        f"window.FULL_COGS_PAYLOAD = window.BBQ_PAYLOADS.full_cogs || {{}};\n"
    )

    # Pre-write secret & private filename leak gate
    for forbidden_tok in ("CLOVER_API_KEY", "DATA_VAULT_KEY", "91714857", "yellow_rose_bbq_cogs.csv"):
        if forbidden_tok in js_content:
            raise RuntimeError(f"[SECURITY ABORT] Forbidden token '{forbidden_tok}' detected in payloads.js!")

    outpath = analytics_dir / "payloads.js"
    tmp_path = analytics_dir / "payloads.js.tmp"
    with open(tmp_path, 'w') as f:
        f.write(js_content)
    os.replace(tmp_path, outpath)

    print(f"[PAYLOADS] Built {len(payloads)} sections ({warn_count} warnings, {outpath.stat().st_size / 1024:.1f} KB) -> {outpath}")
    section_sizes = sorted(
        ((k, len(json.dumps(v, separators=(",", ":"))) / 1024.0) for k, v in payloads.items()),
        key=lambda kv: kv[1],
        reverse=True,
    )
    top_summary = ", ".join(f"{k}:{sz:.1f}KB" for k, sz in section_sizes[:6])
    print(f"[PAYLOADS] Top sections: {top_summary}")

    # Sync ?v= cache-buster hash in index.html
    try:
        import subprocess
        bump_script = analytics_dir.parent.parent / "scripts" / "bump_asset_versions.py"
        if bump_script.exists():
            subprocess.run([sys.executable, str(bump_script)], check=False)
    except Exception as e:
        print(f"[WARN] bump_asset_versions.py skipped: {e}")

    # Generate sync_status.json so payload and sync status are always in sync
    p_data = payloads.get("predictive_payload", {})
    sk = p_data.get("summary_kpis", {})
    cogs = sk.get("estimated_24h_cogs_usd", 0)
    staff = sk.get("recommended_staff", 0)
    hours = sk.get("pitmaster_hours", 0)
    fc = sk.get("estimated_food_cost_pct")
    msg = f"Est. Meat Cost: ${cogs:,.2f} ({fc if fc is not None else '--'}% of sales)" if cogs else "Live POS & Analytics Data Synchronized"

    git_sha = "unknown"
    try:
        import subprocess
        git_sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(analytics_dir.parent.parent),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip() or "unknown"
    except Exception:
        pass

    runner_label = "Every 30 minutes via GitHub Actions" if os.environ.get("GITHUB_ACTIONS") else "Every 30 minutes via local cron"
    status = {
        "last_synced_at": now_ny.isoformat(),
        "status": "success",
        "message": msg,
        "next_scheduled_sync": runner_label,
        "schema_version": payloads.get("schema_version", "2.4"),
        "git_sha": git_sha,
    }

    for target_dir in [analytics_dir, analytics_dir.parent.parent / "analytics"]:
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            with open(target_dir / "sync_status.json", "w") as sf:
                json.dump(status, sf, indent=2)
            print(f"Successfully generated {target_dir / 'sync_status.json'}")
        except Exception as e:
            print(f"[WARN] Failed to write sync_status.json to {target_dir}: {e}")

if __name__ == "__main__":
    build_payloads()
