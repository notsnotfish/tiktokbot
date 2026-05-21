import asyncio
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import discord
from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent

HEARTBEAT_PATH = Path("/tmp/bot_heartbeat")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def env_color(name: str, default: str = "0xFE2C55") -> int:
    value = os.getenv(name, default).strip().lower()
    if value.startswith("#"):
        value = value[1:]
    if value.startswith("0x"):
        value = value[2:]
    return int(value, 16)


DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DISCORD_CHANNEL_ID = env_int("DISCORD_CHANNEL_ID", 0)
TIKTOK_USERNAME = os.getenv("TIKTOK_USERNAME", "@yourusername").strip()
PING_ROLE_ID = env_int("PING_ROLE_ID", 0)
RECONNECT_DELAY = env_int("RECONNECT_DELAY", 60)
SEND_OFFLINE_MESSAGE = env_bool("SEND_OFFLINE_MESSAGE", False)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

EMBED_COLOR = env_color("EMBED_COLOR", "0xFE2C55")
EMBED_TITLE = os.getenv("EMBED_TITLE", "🔴 Now Live on TikTok")
EMBED_DESCRIPTION = os.getenv(
    "EMBED_DESCRIPTION",
    "**{username}** just went live. Jump in now before the stream ends.",
)
EMBED_FOOTER = os.getenv("EMBED_FOOTER", "TikTok Live Alert")
BOT_DISPLAY_NAME = os.getenv("BOT_DISPLAY_NAME", "TikTok Watcher")
WATCH_BUTTON_LABEL = os.getenv("WATCH_BUTTON_LABEL", "Open TikTok Live")
EMBED_USE_THUMBNAIL = env_bool("EMBED_USE_THUMBNAIL", True)
EMBED_USE_PREVIEW_IMAGE = env_bool("EMBED_USE_PREVIEW_IMAGE", False)
SHOW_TIMESTAMP = env_bool("SHOW_TIMESTAMP", True)
SHOW_CREATOR_FIELD = env_bool("SHOW_CREATOR_FIELD", True)
SHOW_CATEGORY_FIELD = env_bool("SHOW_CATEGORY_FIELD", False)
SHOW_VIEWER_COUNT = env_bool("SHOW_VIEWER_COUNT", False)

PROFILE_IMAGE_URL = os.getenv("PROFILE_IMAGE_URL", "").strip()
PREVIEW_IMAGE_URL = os.getenv("PREVIEW_IMAGE_URL", "").strip()
DEFAULT_CATEGORY = os.getenv("DEFAULT_CATEGORY", "Live")
DEFAULT_STREAM_TITLE = os.getenv("DEFAULT_STREAM_TITLE", "")
DEFAULT_VIEWER_COUNT = env_int("DEFAULT_VIEWER_COUNT", 0)

if not DISCORD_TOKEN:
    raise RuntimeError("DISCORD_TOKEN is required")
if not DISCORD_CHANNEL_ID:
    raise RuntimeError("DISCORD_CHANNEL_ID is required")

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("tiktok-live-bot")

intents = discord.Intents.default()
bot = discord.Client(intents=intents)

is_live = False
watcher_task = None
current_client = None


async def resolve_channel() -> discord.abc.Messageable:
    channel = bot.get_channel(DISCORD_CHANNEL_ID)
    if channel is None:
        channel = await bot.fetch_channel(DISCORD_CHANNEL_ID)
    return channel


def build_live_embed() -> discord.Embed:
    live_url = f"https://www.tiktok.com/{TIKTOK_USERNAME}/live"
    description = EMBED_DESCRIPTION.format(username=TIKTOK_USERNAME, live_url=live_url)

    embed = discord.Embed(
        title=EMBED_TITLE[:256],
        description=description[:4096],
        url=live_url,
        color=EMBED_COLOR,
        timestamp=datetime.now(timezone.utc) if SHOW_TIMESTAMP else discord.utils.MISSING,
    )

    author_icon = PROFILE_IMAGE_URL or discord.Embed.Empty
    embed.set_author(name=BOT_DISPLAY_NAME[:256], url=live_url, icon_url=author_icon)

    if EMBED_USE_THUMBNAIL and PROFILE_IMAGE_URL:
        embed.set_thumbnail(url=PROFILE_IMAGE_URL)

    if EMBED_USE_PREVIEW_IMAGE and PREVIEW_IMAGE_URL:
        embed.set_image(url=PREVIEW_IMAGE_URL)

    if SHOW_CREATOR_FIELD:
        embed.add_field(name="Creator", value=TIKTOK_USERNAME[:1024], inline=True)

    if SHOW_CATEGORY_FIELD:
        embed.add_field(name="Category", value=(DEFAULT_CATEGORY or "Live")[:1024], inline=True)

    if SHOW_VIEWER_COUNT:
        viewers = f"{DEFAULT_VIEWER_COUNT:,}" if DEFAULT_VIEWER_COUNT > 0 else "Hidden"
        embed.add_field(name="Viewers", value=viewers[:1024], inline=True)

    if DEFAULT_STREAM_TITLE:
        embed.add_field(name="Stream Title", value=DEFAULT_STREAM_TITLE[:1024], inline=False)

    embed.add_field(name="Watch", value=f"[{WATCH_BUTTON_LABEL}]({live_url})"[:1024], inline=False)
    embed.set_footer(text=EMBED_FOOTER[:2048])
    return embed


def build_offline_embed() -> discord.Embed:
    embed = discord.Embed(
        title="⚫ Stream Ended",
        description=f"**{TIKTOK_USERNAME}**'s stream has ended.",
        color=discord.Color.dark_gray(),
        timestamp=datetime.now(timezone.utc) if SHOW_TIMESTAMP else discord.utils.MISSING,
    )
    embed.set_footer(text=EMBED_FOOTER[:2048])
    return embed


async def send_live_notification() -> None:
    channel = await resolve_channel()
    role_mention = f"<@&{PING_ROLE_ID}>" if PING_ROLE_ID else None
    await channel.send(content=role_mention, embed=build_live_embed())
    logger.info("Sent live notification for %s", TIKTOK_USERNAME)


async def send_offline_notification() -> None:
    channel = await resolve_channel()
    await channel.send(embed=build_offline_embed())
    logger.info("Sent offline notification for %s", TIKTOK_USERNAME)


def make_tiktok_client() -> TikTokLiveClient:
    client = TikTokLiveClient(unique_id=TIKTOK_USERNAME)

    @client.on(ConnectEvent)
    async def on_connect(event: ConnectEvent):
        global is_live
        logger.info("Connected to TikTok live for %s", event.unique_id)
        if not is_live:
            is_live = True
            await send_live_notification()

    @client.on(DisconnectEvent)
    async def on_disconnect(event: DisconnectEvent):
        global is_live
        logger.warning("Disconnected from TikTok live for %s", getattr(event, "unique_id", TIKTOK_USERNAME))
        if is_live:
            is_live = False
            if SEND_OFFLINE_MESSAGE:
                await send_offline_notification()

    return client


async def tiktok_loop() -> None:
    global current_client, is_live
    await bot.wait_until_ready()
    logger.info("TikTok watcher started for %s", TIKTOK_USERNAME)

    while not bot.is_closed():
        HEARTBEAT_PATH.touch()
        try:
            current_client = make_tiktok_client()
            logger.info("Checking live status for %s", TIKTOK_USERNAME)
            await current_client.start()
        except Exception as exc:
            if is_live:
                logger.warning("TikTok client stopped while marked live: %s", exc)
                is_live = False
                if SEND_OFFLINE_MESSAGE:
                    try:
                        await send_offline_notification()
                    except Exception as notify_exc:
                        logger.exception("Failed to send offline notification: %s", notify_exc)
            logger.info("TikTok not live or connection failed: %s", exc)
        finally:
            HEARTBEAT_PATH.touch()
            current_client = None

        await asyncio.sleep(RECONNECT_DELAY)


@bot.event
async def on_ready() -> None:
    global watcher_task
    logger.info("Logged in as %s (%s)", bot.user, bot.user.id if bot.user else "unknown")
    if watcher_task is None or watcher_task.done():
        watcher_task = asyncio.create_task(tiktok_loop())


def main() -> None:
    bot.run(DISCORD_TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
