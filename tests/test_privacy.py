import os
import subprocess
import sys


def test_onnxruntime_telemetry_disabled_on_import():
    env = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    out = subprocess.run(
        [sys.executable, "-c", "import ik_engine, os; print(os.environ.get('ORT_DISABLE_TELEMETRY'))"],
        env=env, capture_output=True, text=True, check=True,
    )
    assert out.stdout.strip() == "1"
