# TikTok Live Discord Notifier

A Docker-ready Discord bot that sends a polished embed when a TikTok account goes live.

## Files

- `app/bot.py` - main bot
- `app/healthcheck.py` - Docker healthcheck heartbeat checker
- `app/requirements.txt` - Python dependencies
- `Dockerfile` - container image
- `compose.yml` - Docker Compose for ZimaOS or any Linux host
- `.env.example` - environment template

## Quick Start

1. Copy `.env.example` to `.env`
2. Fill in your Discord token, channel ID, and TikTok username
3. Run:

```bash
docker compose -f compose.yml up -d --build
```

4. Watch logs:

```bash
docker logs -f tiktok-live-bot
```

## ZimaOS Notes

- Keep the project in a persistent folder such as `/DATA/AppData/tiktok-live-bot`
- Copy `.env.example` to `.env`, edit it, then run Compose from that folder
- This project uses `build: .`, which fits a local-build workflow on your server

## Customization

### Core bot settings

- `DISCORD_TOKEN` - bot token
- `DISCORD_CHANNEL_ID` - channel to post in
- `TIKTOK_USERNAME` - account to monitor, including `@`
- `PING_ROLE_ID` - optional role mention
- `RECONNECT_DELAY` - seconds between retries
- `SEND_OFFLINE_MESSAGE` - send stream ended embed
- `LOG_LEVEL` - `DEBUG`, `INFO`, `WARNING`, `ERROR`

### Embed branding

- `EMBED_COLOR` - hex color like `0xFE2C55`
- `EMBED_TITLE` - embed title
- `EMBED_DESCRIPTION` - supports `{username}` and `{live_url}` placeholders
- `EMBED_FOOTER` - footer text
- `BOT_DISPLAY_NAME` - author line text
- `WATCH_BUTTON_LABEL` - text for the watch link field

### Embed layout toggles

- `EMBED_USE_THUMBNAIL` - show `PROFILE_IMAGE_URL` as thumbnail
- `EMBED_USE_PREVIEW_IMAGE` - show `PREVIEW_IMAGE_URL` as large image
- `SHOW_TIMESTAMP` - include embed timestamp
- `SHOW_CREATOR_FIELD` - show creator field
- `SHOW_CATEGORY_FIELD` - show category field using `DEFAULT_CATEGORY`
- `SHOW_VIEWER_COUNT` - show viewer field using `DEFAULT_VIEWER_COUNT`

### Optional rich content

- `PROFILE_IMAGE_URL` - avatar or creator image URL
- `PREVIEW_IMAGE_URL` - preview banner image URL
- `DEFAULT_CATEGORY` - fallback category label
- `DEFAULT_STREAM_TITLE` - extra stream title field
- `DEFAULT_VIEWER_COUNT` - fake or fallback viewer count

## Recommended Deploy Flow

```bash
cp .env.example .env
nano .env
docker compose -f compose.yml up -d --build
docker logs -f tiktok-live-bot
```

## Updating

```bash
git pull
docker compose -f compose.yml up -d --build
docker image prune -f
```

## Notes

This bot uses the unofficial `TikTokLive` Python library to detect live sessions, so it may require updates if TikTok changes its internals.
