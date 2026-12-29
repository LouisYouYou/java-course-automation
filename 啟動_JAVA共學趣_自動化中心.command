#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# JAVA共學趣｜macOS 雙擊終端機啟動腳本（對應 Windows 啟動_JAVA共學趣_自動化中心.bat）
# ==============================================================================

SOURCE="${BASH_SOURCE[0]}"
while [ -L "$SOURCE" ]; do
  DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
  SOURCE="$(readlink "$SOURCE")"
  [[ "$SOURCE" != /* ]] && SOURCE="$DIR/$SOURCE"
done
PROJECT_DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
cd "$PROJECT_DIR"

export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"

PYTHON_BIN=""
if [ -x "$PROJECT_DIR/.venv/bin/python3" ]; then
  PYTHON_BIN="$PROJECT_DIR/.venv/bin/python3"
elif [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
  PYTHON_BIN="$PROJECT_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
fi

if [ -z "$PYTHON_BIN" ]; then
  echo "[ERROR] 找不到可用的 Python 3，請先執行 brew install python。" >&2
  if [ -t 0 ]; then
    read -r -p "按 Enter 鍵關閉視窗..."
  fi
  exit 1
fi

echo "================================================================"
echo "  JAVA共學趣｜macOS 自動化中心（終端機模式）"
echo "  專案目錄：$PROJECT_DIR"
echo "  Python  ：$PYTHON_BIN"
echo "================================================================"

CHILD_PID=""
cleanup() {
  if [ -n "$CHILD_PID" ] && kill -0 "$CHILD_PID" 2>/dev/null; then
    kill -TERM "$CHILD_PID" 2>/dev/null || true
    wait "$CHILD_PID" 2>/dev/null || true
  fi
  exit 0
}
trap cleanup INT TERM HUP

set +e
"$PYTHON_BIN" -u "$PROJECT_DIR/portable_server.py" "$@" &
CHILD_PID=$!
wait "$CHILD_PID"
EXIT_CODE=$?
set -e

if [ "$EXIT_CODE" -ne 0 ] && [ "$EXIT_CODE" -ne 130 ] && [ "$EXIT_CODE" -ne 143 ]; then
  echo ""
  echo "[ERROR] 伺服器異常結束（exit code: $EXIT_CODE）。" >&2
  if [ -t 0 ]; then
    read -r -p "按 Enter 鍵關閉視窗..."
  fi
  exit "$EXIT_CODE"
fi
