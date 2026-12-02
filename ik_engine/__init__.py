"""ik-engine: local ASR models behind an OpenAI-compatible HTTP/WS API."""
import os

# ONNX Runtime official builds ship 1DS telemetry ON by default (its Privacy.md,
# 1.32.0). It must be off before onnxruntime initializes in this process.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
