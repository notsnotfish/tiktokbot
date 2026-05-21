import os
import sys
import time
from pathlib import Path

HEARTBEAT_PATH = Path("/tmp/bot_heartbeat")
MAX_AGE_SECONDS = int(os.getenv("HEALTHCHECK_MAX_AGE", "180"))

required = ["DISCORD_TOKEN", "DISCORD_CHANNEL_ID", "TIKTOK_USERNAME"]
missing = [name for name in required if not os.getenv(name)]
if missing:
    sys.exit(1)

if not HEARTBEAT_PATH.exists():
    sys.exit(1)

age = time.time() - HEARTBEAT_PATH.stat().st_mtime
sys.exit(0 if age <= MAX_AGE_SECONDS else 1)
