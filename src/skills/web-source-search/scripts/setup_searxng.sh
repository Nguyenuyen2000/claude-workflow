#!/bin/bash
# Install (once) and start a local SearXNG on 127.0.0.1:8888 with JSON output enabled. No root needed.
#   bash setup_searxng.sh            install if missing, then start
#   bash setup_searxng.sh stop       stop it
set -e
SRC=${SEARXNG_DIR:-$HOME/searxng}
CFG=${SEARXNG_CFG:-$HOME/searxng-config}
PORT=${SEARXNG_PORT:-8888}
mkdir -p "$CFG"
if [ "$1" = "stop" ]; then
  [ -f "$CFG/searxng.pid" ] && kill "$(cat "$CFG/searxng.pid")" 2>/dev/null && echo "stopped"; exit 0
fi
if curl -s -m 3 "http://127.0.0.1:$PORT/healthz" >/dev/null; then echo "SearXNG already running on :$PORT"; exit 0; fi
if [ ! -d "$SRC/.venv" ]; then
  git clone -q --depth 1 https://github.com/searxng/searxng.git "$SRC"
  python3 -m venv "$SRC/.venv"
  "$SRC/.venv/bin/pip" install -q -U pip setuptools wheel
  "$SRC/.venv/bin/pip" install -q -r "$SRC/requirements.txt"
  "$SRC/.venv/bin/pip" install -q --no-build-isolation -e "$SRC"
fi
if [ ! -f "$CFG/settings.yml" ]; then
  cat > "$CFG/settings.yml" <<YML
# Local-only SearXNG for source discovery. Edit keep_only after running test_engines.py.
use_default_settings:
  engines:
    keep_only: [google, bing, duckduckgo, brave, mojeek, startpage, yahoo, qwant, presearch, yandex]
general:
  instance_name: "searx-local"
  enable_metrics: false
search:
  safe_search: 0
  formats: [html, json]
server:
  bind_address: "127.0.0.1"
  port: $PORT
  secret_key: "$(python3 -c 'import secrets;print(secrets.token_hex(32))')"
  limiter: false
  image_proxy: false
  public_instance: false
outgoing:
  request_timeout: 6.0
  max_request_timeout: 15.0
YML
fi
cd "$SRC"
SEARXNG_SETTINGS_PATH="$CFG/settings.yml" nohup .venv/bin/python -m searx.webapp > "$CFG/searxng.log" 2>&1 &
echo $! > "$CFG/searxng.pid"
for i in $(seq 1 30); do curl -s -m 2 "http://127.0.0.1:$PORT/healthz" >/dev/null && break; sleep 1; done
curl -s -m 2 "http://127.0.0.1:$PORT/healthz" >/dev/null && echo "SearXNG running: http://127.0.0.1:$PORT (pid $(cat "$CFG/searxng.pid"))" \
  || { echo "SearXNG failed to start, see $CFG/searxng.log"; exit 1; }
