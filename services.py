"""Outside services: Google Text-to-Speech, Pexels footage, YouTube Data API."""
import json, os, subprocess, datetime
import requests

PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "")
DEFAULT_VOICE = os.environ.get("DEFAULT_VOICE", "en-IN-Chirp3-HD-Charon")
SCENE_PAD = 0.25  # seconds of silence after each line


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout
    return float(out.strip())


# ---------------- voice ----------------
def list_voices(language_code="en-IN"):
    from google.cloud import texttospeech
    client = texttospeech.TextToSpeechClient()
    voices = client.list_voices(language_code=language_code).voices
    return [{"name": v.name, "gender": texttospeech.SsmlVoiceGender(v.ssml_gender).name} for v in voices]


def synthesize(lines, workdir, voice=None, speaking_rate=1.08):
    """Makes one MP3 per line, joins them with short pauses.
    Returns (full_audio_path, [scene durations])."""
    voice = voice or DEFAULT_VOICE
    paths = []
    if os.environ.get("TTS_ENGINE", "google") == "kokoro":  # free open-source voice, runs locally
        import soundfile as sf
        from kokoro_onnx import Kokoro
        mdir = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.kokoro"))
        k = Kokoro(os.path.join(mdir, "kokoro-v1.0.onnx"), os.path.join(mdir, "voices-v1.0.bin"))
        kvoice = voice if voice and "-" not in voice else os.environ.get("KOKORO_VOICE", "am_michael")
        for i, line in enumerate(lines):
            samples, sr = k.create(line, voice=kvoice, speed=speaking_rate, lang="en-us")
            p = os.path.join(workdir, f"line_{i:02d}.wav")
            sf.write(p, samples, sr)
            paths.append(p)
    elif os.environ.get("DRY_RUN") == "1":  # no voice account: silent audio, estimated timing
        for i, line in enumerate(lines):
            d = max(1.5, len(line.split()) / 2.7)
            p = os.path.join(workdir, f"line_{i:02d}.mp3")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=44100:cl=mono", "-t", f"{d:.2f}", p], check=True)
            paths.append(p)
    else:
        from google.cloud import texttospeech
        client = texttospeech.TextToSpeechClient()
        lang = "-".join(voice.split("-")[:2])
        for i, line in enumerate(lines):
            resp = client.synthesize_speech(
                input=texttospeech.SynthesisInput(text=line),
                voice=texttospeech.VoiceSelectionParams(language_code=lang, name=voice),
                audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3,
                                                      speaking_rate=speaking_rate))
            p = os.path.join(workdir, f"line_{i:02d}.mp3")
            with open(p, "wb") as f:
                f.write(resp.audio_content)
            paths.append(p)
    return join_lines(paths, workdir)


def join_lines(paths, workdir):
    """Pads each voice line with a short pause and joins them. Returns (audio, [durations])."""
    durs = []
    padded = []
    for i, p in enumerate(paths):
        q = os.path.join(workdir, f"pad_{i:02d}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-af", f"apad=pad_dur={SCENE_PAD}",
                        "-ar", "44100", "-ac", "1", q], check=True)
        padded.append(q)
        durs.append(duration(q))
    lst = os.path.join(workdir, "audio_list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{q}'\n" for q in padded)
    full = os.path.join(workdir, "narration.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", full],
                   check=True)
    return full, durs


# ---------------- footage ----------------
def search_footage(query, count=4, orientation="portrait"):
    if not PEXELS_KEY:
        raise RuntimeError("PEXELS_API_KEY is not set")
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": PEXELS_KEY},
                     params={"query": query, "orientation": orientation, "per_page": count, "size": "medium"},
                     timeout=30)
    r.raise_for_status()
    out = []
    for v in r.json().get("videos", []):
        files = [f for f in v["video_files"] if f.get("height") and f["height"] >= 1280 and f["file_type"] == "video/mp4"]
        files.sort(key=lambda f: abs(f["height"] - 1920))
        if files:
            out.append({"id": v["id"], "url": files[0]["link"], "page": v["url"],
                        "by": v["user"]["name"], "seconds": v["duration"]})
    return out


def download(url, path):
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return path


# ---------------- YouTube ----------------
def _youtube():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/youtube.upload",
                                "https://www.googleapis.com/auth/youtube.readonly"])
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(path, title, description, tags, privacy="private"):
    from googleapiclient.http import MediaFileUpload
    if privacy not in ("private", "unlisted"):
        raise ValueError("Only private or unlisted uploads are allowed; the owner publishes manually.")
    body = {
        "snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:30],
                    "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    req = _youtube().videos().insert(part="snippet,status", body=body,
                                     media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return {"video_id": resp["id"], "studio_url": f"https://studio.youtube.com/video/{resp['id']}/edit",
            "watch_url": f"https://youtube.com/shorts/{resp['id']}", "privacy": privacy}


def youtube_search(query, days=14, region="IN", max_results=10, shorts_only=True):
    yt = _youtube()
    after = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    s = yt.search().list(part="snippet", q=query, type="video", order="viewCount", publishedAfter=after,
                         regionCode=region, maxResults=max_results,
                         videoDuration="short" if shorts_only else "any").execute()
    ids = [i["id"]["videoId"] for i in s.get("items", [])]
    if not ids:
        return []
    v = yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute()
    return [{"title": x["snippet"]["title"], "channel": x["snippet"]["channelTitle"],
             "published": x["snippet"]["publishedAt"][:10],
             "views": int(x["statistics"].get("viewCount", 0)), "url": f"https://youtube.com/watch?v={x['id']}"}
            for x in v.get("items", [])]


def my_recent_videos(n=10):
    yt = _youtube()
    ch = yt.channels().list(part="contentDetails,snippet,statistics", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=n).execute()["items"]
    ids = [i["contentDetails"]["videoId"] for i in items]
    stats = yt.videos().list(part="snippet,statistics,status", id=",".join(ids)).execute()["items"] if ids else []
    return {"channel": ch["snippet"]["title"], "subscribers": ch["statistics"].get("subscriberCount"),
            "videos": [{"title": s["snippet"]["title"], "published": s["snippet"]["publishedAt"][:10],
                        "privacy": s["status"]["privacyStatus"], "views": int(s["statistics"].get("viewCount", 0)),
                        "likes": int(s["statistics"].get("likeCount", 0)),
                        "comments": int(s["statistics"].get("commentCount", 0))} for s in stats]}
