#!/usr/bin/env bash
# Separate local Mac trial. Do not reuse the application or production volumes.
set -euo pipefail
cd "$(dirname "$0")/.."
export WEB_PORT=13000 API_PORT=18000 CHAT_WORKER_PORT=18769
export QDRANT_PORT=16334 POSTGRES_PORT=15435
export QDRANT_URL=http://127.0.0.1:16334
export HF_HUB_OFFLINE=1 CHAT_TEST_TRACES=0
compose=(docker compose -f docker-compose.yml -p telecom-dialogue)
native=(uv run --offline --isolated --python 3.12 --with-requirements requirements.prod-native.txt python)
if [[ "${1:-}" == "--web" ]]; then
  shift
  export SEARXNG_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  compose+=(-f docker-compose.web.yml)
fi
case "$*" in
  --check)
    POSTGRES_PASSWORD=check-only "${compose[@]}" config --quiet
    exit 0 ;;
  --stop)
    "${compose[@]}" stop
    exit 0 ;;
  '') ;;
  *) echo "Usage: bash scripts/try_dialogue.sh [--web] [--check|--stop]" >&2; exit 2 ;;
esac
docker info >/dev/null
"${native[@]}" - <<'PY'
from scripts.production import check_encoder
from app.generation import NativeInstruct
check_encoder()
text, first, _ = NativeInstruct().complete("Répondez oui.", 8)
if not text or first is None:
    raise RuntimeError("Moteur MLX indisponible")
PY
CHAT_BGE_MODEL="$("${native[@]}" -c 'from scripts.production import check_reranker; print(check_reranker())' | tail -n 1)"
export CHAT_BGE_MODEL
test -f "$CHAT_BGE_MODEL/model.safetensors"
python3 scripts/init_env.py
"${compose[@]}" up -d --wait --wait-timeout 120 postgres qdrant
"${native[@]}" -m scripts.production index
"${compose[@]}" up -d --build --wait --wait-timeout 180 backend frontend
echo 'Ouvrez http://127.0.0.1:13000 après le démarrage du moteur. Gardez ce terminal ouvert.'
exec "${native[@]}" -m scripts.chat_worker
