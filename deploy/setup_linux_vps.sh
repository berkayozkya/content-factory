#!/usr/bin/env bash
# =============================================================================
# Content Factory — One-Click Ubuntu/Debian Linux VPS Setup + Daily Cron
# Usage:
#   chmod +x deploy/setup_linux_vps.sh
#   ./deploy/setup_linux_vps.sh [CRON_HOUR]   # default: 08 (runs daily at 08:00)
# =============================================================================
set -euo pipefail

CRON_HOUR="${1:-08}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FACTORY_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_DIR="$FACTORY_DIR/.venv"

echo "=== [1/4] Installing system packages (FFmpeg, Python3, Fonts) ==="
sudo apt-get update -y
sudo apt-get install -y ffmpeg python3 python3-venv python3-pip fonts-dejavu-core fonts-noto-core

echo "=== [2/4] Creating isolated Python virtual environment ==="
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$FACTORY_DIR/requirements.txt"

echo "=== [3/4] Running VPS readiness self-check (--dry-run) ==="
"$VENV_DIR/bin/python" "$FACTORY_DIR/daily_factory.py" --dry-run

echo "=== [4/4] Installing daily cron job (every day at ${CRON_HOUR}:00) ==="
mkdir -p "$FACTORY_DIR/output/logs"
LOCK_FILE="/tmp/content_factory_daily.lock"
CRON_CMD="0 ${CRON_HOUR} * * * /usr/bin/flock -n ${LOCK_FILE} ${VENV_DIR}/bin/python -u ${FACTORY_DIR}/daily_factory.py --move --publish --keep-days 14 >> ${FACTORY_DIR}/output/logs/cron.log 2>&1"

# Replace any existing content_factory cron entry cleanly
( crontab -l 2>/dev/null | grep -v "daily_factory.py" || true; echo "$CRON_CMD" ) | crontab -

echo ""
echo "DONE! Content Factory is armed on this VPS."
echo "  - Daily schedule : Every day at ${CRON_HOUR}:00 (all 4 channels)"
echo "  - Ready outputs  : ${FACTORY_DIR}/output/daily_ready/YYYY-MM-DD/"
echo "  - Manual test    : ${VENV_DIR}/bin/python ${FACTORY_DIR}/daily_factory.py --channel english"
echo "  - Cron logs      : ${FACTORY_DIR}/output/logs/cron.log"
