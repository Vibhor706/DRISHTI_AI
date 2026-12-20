set -e
cd "$(dirname "$0")/.."
python -m uvicorn drishti.studio:app --host 127.0.0.1 --port 8517 >/tmp/webserver 2>&1 & PID=$!;trap 'kill "$PID" 2>/dev/null||true' EXIT
for i in {1..60};do curl -sf http://127.0.0.1:8517/api/info >/dev/null && break;sleep .4;done
node "${1:-qa/browser.cjs}"
