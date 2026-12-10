import shutil
import tempfile
import unittest
import sys
from pathlib import Path
from unittest import mock

# Ensure root dir is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from clover_api.analytics import (
    arima_baseline,
    dashboard,
    event_impact,
    shift_forecast,
    weather_impact,
)
from clover_api.analytics.dashboard import export_dashboard_data
from clover_api.analytics.arima_baseline import build_arima_forecast
from clover_api.analytics.event_impact import run_event_impact_analysis
from clover_api.analytics.weather_impact import run_weather_impact_analysis
from clover_api.analytics.shift_forecast import build_shift_forecast


class TestPipelineExecution(unittest.TestCase):
    """
    Tests that the core analytics pipeline functions can execute fully
    without raising exceptions (e.g. KeyError on missing payload elements).
    Redirects output directories to a TemporaryDirectory so unittest leaves
    git status 100% clean.
    """
    def test_pipeline_execution(self):
        real_analytics_dir = ROOT_DIR / "clover_api" / "analytics"
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for jf in real_analytics_dir.glob("*.json"):
                shutil.copy2(jf, tmp_path / jf.name)
            patches = [
                mock.patch.object(dashboard, "ANALYTICS_DIR", tmp_path),
                mock.patch.object(arima_baseline, "ANALYTICS_DIR", tmp_path),
                mock.patch.object(event_impact, "ANALYTICS_DIR", tmp_path),
                mock.patch.object(event_impact, "CALENDAR_PATH", tmp_path / "calendar_events.json"),
                mock.patch.object(event_impact, "HISTORICAL_PATH", tmp_path / "historical_payload.json"),
                mock.patch.object(weather_impact, "ANALYTICS_DIR", tmp_path),
                mock.patch.object(shift_forecast, "ANALYTICS_DIR", tmp_path),
            ]
            active = []
            for p in patches:
                try:
                    p.start()
                    active.append(p)
                except AttributeError:
                    pass
            try:
                # 1. Dashboard payload
                try:
                    export_dashboard_data()
                except Exception as e:
                    self.fail(f"Dashboard export failed: {e}")

                # 2. ARIMA baseline payload
                try:
                    build_arima_forecast()
                except Exception as e:
                    self.fail(f"ARIMA baseline export failed: {e}")

                # 3. Event Impact payload
                try:
                    run_event_impact_analysis()
                except Exception as e:
                    self.fail(f"Event impact export failed: {e}")

                # 4. Weather Impact payload
                try:
                    run_weather_impact_analysis()
                except Exception as e:
                    self.fail(f"Weather impact export failed: {e}")

                # 5. Shift Forecast payload
                try:
                    build_shift_forecast()
                except Exception as e:
                    self.fail(f"Shift forecast export failed: {e}")
            finally:
                for p in reversed(active):
                    p.stop()

    def test_standalone_script_execution(self):
        """
        Verify that analytics scripts execute cleanly as standalone CLI processes
        (reproducing CI invocation without relying on PYTHONPATH or root sys.path).
        Restores tracked analytics JSONs afterward so git status stays clean.
        """
        import subprocess

        analytics_dir = ROOT_DIR / "clover_api" / "analytics"
        targets = [
            analytics_dir / "food_cost_payload.json",
            analytics_dir / "anomaly_payload.json",
            analytics_dir / "predictive_payload.json",
        ]
        backups = {p: p.read_bytes() for p in targets if p.exists()}
        scripts_to_test = [
            analytics_dir / "food_cost_engine.py",
            analytics_dir / "anomaly_detector.py",
            analytics_dir / "ml_model.py",
        ]
        try:
            for script in scripts_to_test:
                result = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=str(ROOT_DIR),
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    f"Standalone execution of {script.name} failed with code {result.returncode}:\n"
                    f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
                )
        finally:
            for p, content in backups.items():
                p.write_bytes(content)


if __name__ == '__main__':
    unittest.main()
