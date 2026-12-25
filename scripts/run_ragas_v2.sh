#!/usr/bin/env bash
# Keep the MLX and Ragas dependency sets isolated. Use only cached packages and weights.
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 RAGAS_DO_NOT_TRACK=true
export LANGCHAIN_TRACING_V2=false LANGSMITH_TRACING=false PYTHONUNBUFFERED=1
unset OPENAI_API_KEY OPENAI_BASE_URL OPENAI_API_BASE
exec uv run --offline --isolated --python 3.12 --with mlx-lm==0.32.2 \
  sh -c 'export MLX_PYTHON="$(command -v python)"
    exec uv run --offline --isolated --python 3.12 --with-requirements requirements.m4.txt python -m scripts.run_ragas_v2 "$@"' sh "$@"
