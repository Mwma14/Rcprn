# START OF FILE config.py
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    env_path = Path('.') / '.env'
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

# Your bot's token from BotFather. This is the only mandatory value.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")  # Set via environment variable

# The Telegram ID of the user who will be the first super-admin.
# The bot will automatically grant this user admin privileges on first run.
INITIAL_ADMIN_ID = int(os.environ.get("INITIAL_ADMIN_ID", "0"))

# Filename for the persistent scheduler database
SCHEDULER_DB_FILE = "scheduler.sqlite"

# --- NEW SETTINGS FOR SESSION FORWARDING ---
# These lines were missing.

# (Optional) The ID of the Telegram group where session files should be sent.
# The group MUST have "Topics" enabled.
# To get this ID, forward a message from your group to a bot like @userinfobot
# It will be a negative number, e.g., -1001234567890
SESSION_LOG_CHANNEL_ID = int(os.environ.get("SESSION_LOG_CHANNEL_ID", "0"))

# (Optional) Set to True to enable sending session files to the log group.
# Set to False to disable this feature.
ENABLE_SESSION_FORWARDING = os.environ.get("ENABLE_SESSION_FORWARDING", "False").lower() in ("true", "1", "yes")

# --- NEW: SETTING FOR FORCE JOIN ---
# (Optional) The username or ID of the channel users must join to use the bot.
# Examples: '@mychannel' (for public channels) or -1001234567890 (for private channels).
# The bot MUST be an administrator in this channel with permission to view members.
# Set to "" (an empty string) to disable this feature.
FORCE_JOIN_CHANNEL_ID = os.environ.get("FORCE_JOIN_CHANNEL_ID", "")