# ik-engine image.
#   CPU (default):  docker build -t ik-engine .
#   GPU:            docker build -t ik-engine:gpu --build-arg FLAVOR=gpu --build-arg DEVICE=cuda \
#                     --build-arg BASE=nvidia/cuda:12.6.3-cudnn-runtime-ubuntu24.04 .
# TODO(owner): pin BASE by a dated digest once the stand host is chosen (rules: stands-and-deploys).
ARG BASE=python:3.12-slim-bookworm
FROM ${BASE}

ARG FLAVOR=cpu
ARG DEVICE=cpu
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HF_HOME=/models/hf IK_CACHE_DIR=/models/ik IK_HOST=0.0.0.0 IK_DEVICE=${DEVICE} IK_MODELS_FILE=/app/models.yaml \
    ORT_DISABLE_TELEMETRY=1

# CUDA bases ship without Python; the slim base already has it in /usr/local.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
 && if ! command -v python3 >/dev/null; then apt-get install -y --no-install-recommends python3 python3-venv; fi \
 && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /venv
ENV PATH=/venv/bin:$PATH

WORKDIR /app
COPY pyproject.toml models.yaml ./
COPY ik_engine ./ik_engine
# sherpa-onnx brings its own onnxruntime (1.28.2 in 2.0.3, no 1DS telemetry);
# whispercpp runs the FUTO baseline. Both are CPU wheels.
RUN pip install --no-cache-dir ".[${FLAVOR},whisper,sherpa,whispercpp,bench]"

RUN useradd --uid 10001 --create-home ik && mkdir -p /models && chown ik /models
USER 10001
VOLUME ["/models"]
EXPOSE 8090
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8090/health')"
CMD ["ik-engine"]
