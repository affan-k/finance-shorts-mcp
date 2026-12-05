"""Finance Shorts MCP server: gives Claude buttons to research, make and upload YouTube Shorts.

Environment variables:
  MCP_SECRET         long random text; the server answers only at /mcp/<MCP_SECRET>
  PEXELS_API_KEY     free key from pexels.com/api
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN   from get_youtube_token.py
  DEFAULT_VOICE      Google voice name, e.g. en-IN-Chirp3-HD-Charon
  CHANNEL_NAME       shown small at the bottom of every video
Google Text-to-Speech uses the Cloud Run service account automatically.
"""
import io, json, os, shutil, tempfile, uuid
import uvicorn
from PIL import Image as PILImage
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.utilities.types import Image
from mcp.server.transport_security import TransportSecuritySettings

import render
import services

SPEC_HELP = """
spec = {
  "tag": "50/30/20 RULE",              # short yellow label at the top
  "currency": "₹",                     # or "$"
  "scenes": [                          # 5-8 scenes, one spoken line each, ~35-50 s total
    {"say": "Your salary is gone by the 20th?",       # what the voice says (also the captions)
     "type": "headline", "lines": ["Salary gone", "by the 20th?"], "highlight": 1,
     "footage": "man looking at empty wallet"},       # Pexels search, or "footage_url"
    {"say": "...", "type": "counter", "label": "Say you earn", "value": 30000, "suffix": "per month"},
    {"say": "...", "type": "split", "total": 30000, "active": 0,
     "segments": [{"pct": 50, "name": "NEEDS", "sub": "Rent, food, bills", "items": ["Rent", "Groceries"]},
                  {"pct": 30, "name": "WANTS"}, {"pct": 20, "name": "SAVINGS"}]},
    {"say": "...", "type": "growth", "monthly": 6000, "months": 12, "tagline": "In just 1 year!"},
    {"say": "...", "type": "list", "title": "3 quick wins", "items": ["...", "...", "..."]},
    {"say": "...", "type": "cta", "lines": ["Follow for daily", "money tips"]}
  ]
}
Optional per scene: "darken" (0-1, default 0.55) to make footage darker behind text.
"""

mcp = MCPServer(
    name="finance-shorts",
    instructions="Tools to research, make and upload finance YouTube Shorts. Uploads are private only; "
                 "the channel owner reviews and publishes. Never give specific stock or fund tips." + SPEC_HELP,
)


def _prepare_footage(spec, workdir):
    used, credits = set(), []
    for i, sc in enumerate(spec["scenes"]):
        url = sc.get("footage_url")
        if not url and sc.get("footage"):
            for clip in services.search_footage(sc["footage"], count=6):
                if clip["id"] not in used:
                    used.add(clip["id"])
                    url = clip["url"]
                    credits.append(f"{clip['by']} (Pexels): {clip['page']}")
                    break
        if url:
            sc["footage_path"] = services.download(url, os.path.join(workdir, f"clip_{i:02d}.mp4"))
    return credits


def _base_spec(spec):
    spec = json.loads(json.dumps(spec))
    spec.setdefault("channel", os.environ.get("CHANNEL_NAME", ""))
    if not spec.get("scenes"):
        raise ValueError("spec needs a non-empty 'scenes' list")
    for sc in spec["scenes"]:
        if sc.get("type", "headline") not in render.GRAPHICS:
            raise ValueError(f"unknown scene type {sc.get('type')}; use one of {list(render.GRAPHICS)}")
        if not sc.get("say"):
            raise ValueError("every scene needs a 'say' line")
    return spec


@mcp.tool(description="Find finance videos on YouTube that got the most views recently (trend research).")
def search_youtube_trends(query: str, days: int = 14, region: str = "IN", shorts_only: bool = True) -> list:
    return services.youtube_search(query, days=days, region=region, shorts_only=shorts_only)


@mcp.tool(description="Search free real-people stock footage (Pexels, portrait 9:16) to check what exists.")
def find_footage(query: str) -> list:
    return services.search_footage(query)


@mcp.tool(description="List Google voices for a language, e.g. en-IN (Indian English) or en-US.")
def list_voices(language_code: str = "en-IN") -> list:
    return services.list_voices(language_code)


@mcp.tool(description="Draw one still frame per scene (with its footage) so you can check the look "
                      "before spending time on the full video. Spec format: see server instructions.")
def preview_video(spec: dict) -> list:
    spec = _base_spec(spec)
    workdir = tempfile.mkdtemp()
    try:
        _prepare_footage(spec, workdir)
        frames = []
        for i, sc in enumerate(spec["scenes"]):
            sc["_dur"] = 5
            p = render.preview(spec, i, 2.5, sc.get("footage_path"), os.path.join(workdir, f"p{i}.png"))
            im = PILImage.open(p).resize((270, 480))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=80)
            frames.append(Image(data=buf.getvalue(), format="jpeg"))
        return frames
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@mcp.tool(description="Make the full Short (voice, footage, animations, captions) and upload it to the "
                      "owner's YouTube channel as PRIVATE (or unlisted). Returns the YouTube Studio link. "
                      "Footage credits and the disclaimer are added to the description automatically.")
def make_and_upload_video(spec: dict, title: str, description: str, tags: list[str],
                          privacy: str = "private", voice: str = "") -> dict:
    spec = _base_spec(spec)
    workdir = tempfile.mkdtemp()
    try:
        credits = _prepare_footage(spec, workdir)
        audio, durs = services.synthesize([sc["say"] for sc in spec["scenes"]], workdir, voice or None)
        out = os.path.join(workdir, f"short_{uuid.uuid4().hex[:8]}.mp4")
        render.render(spec, durs, audio, out, workdir)
        desc = description.rstrip() + "\n\nEducational content only, not financial advice."
        if credits:
            desc += "\n\nStock footage:\n" + "\n".join(credits)
        result = services.upload(out, title, desc, tags, privacy)
        result["seconds"] = round(sum(durs), 1)
        return result
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@mcp.tool(description="Get the channel's recent videos with views, likes and comments, to learn what works.")
def my_channel_stats(count: int = 10) -> dict:
    return services.my_recent_videos(count)


if __name__ == "__main__":
    secret = os.environ.get("MCP_SECRET")
    if not secret or len(secret) < 24:
        raise SystemExit("Set MCP_SECRET to a long random value (24+ characters).")
    app = mcp.streamable_http_app(streamable_http_path=f"/mcp/{secret}", stateless_http=True,
                                  json_response=True,
                                  transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
