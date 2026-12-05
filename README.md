# Finance Shorts MCP

An MCP server that gives Claude buttons to research, make and upload YouTube Shorts for a personal-finance channel.

- **Research:** YouTube Data API (most-viewed recent finance Shorts)
- **Footage:** free real-people clips from Pexels
- **Voice:** Google Cloud Text-to-Speech
- **Video:** animated numbers, budget bars, growth charts and captions drawn in Python (`render.py`), joined with ffmpeg
- **Upload:** YouTube Data API, **private or unlisted only**; the channel owner publishes

## Tools

| Tool | What it does |
|---|---|
| `search_youtube_trends` | Most-viewed recent videos for a query |
| `find_footage` | Pexels portrait clips |
| `list_voices` | Google voices for a language |
| `preview_video` | One still per scene, to check the look |
| `make_and_upload_video` | Full Short, uploaded as private |
| `my_channel_stats` | Recent videos with views, likes, comments |

Scene types for the video spec: `headline`, `counter`, `split`, `growth`, `list`, `cta`.
See `examples/` and the instructions inside `server.py`.

## Setup

Follow [SETUP_GUIDE.md](SETUP_GUIDE.md). No secrets are stored in this repo: they are set as Cloud Run environment variables.

## Local test (no Google account)

```
pip install -r requirements.txt
MCP_SECRET=some_long_random_value_123456 DRY_RUN=1 python server.py
```
`DRY_RUN=1` uses silent audio with estimated timing instead of Google voice.

Every video and description carries "Educational only, not financial advice".
