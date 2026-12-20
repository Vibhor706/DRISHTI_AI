set -eu
cd "$(dirname "$0")/.."
test ! -f yolox_tiny.onnx
DRISHTI_HEADLESS=1 python -m drishti app > /tmp/drishti-launch.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in $(seq 1 100); do
 url=$(grep -oE 'http://127.0.0.1:[0-9]+' /tmp/drishti-launch.log || true)
 if test -n "$url" && curl -sf "$url/api/info" >/dev/null; then break; fi
 sleep .3
done
node qa/clean.cjs "$url"
wait "$pid"
trap - EXIT
echo 'Server exited'
