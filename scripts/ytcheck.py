"""Diagnostic (13/12/2026): why do micro lecture 5/6 YouTube links get 403 from Gemini while lecture 4 worked?
Prints YouTube's oEmbed status per video (200 = public or unlisted, 401/403 = private) and, per Gemini key and
model, whether Gemini can watch the first 20 seconds. Never prints a key."""
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "worker")
import author  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

VIDS = {"L4 (worked 26/11)": "2J5gIb3CNXw", "L5": "s5VY4i5Zteg", "L6": "EjTjywIa714",
        "last-year 4 (worked)": "KimkhXy9cyg", "last-year 5": "vL7ZOTOIYQI", "last-year 6": "P1UAmciNC8I"}
for name, v in VIDS.items():
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={v}&format=json"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            print(f"oembed {name}: {r.status}", flush=True)
    except urllib.error.HTTPError as e:
        print(f"oembed {name}: {e.code}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"oembed {name}: {type(e).__name__}", flush=True)

key = author._keys()[0]
client = genai.Client(api_key=key)
v = VIDS["L4 (worked 26/11)"]
for model in author.WORK_MODELS:
    for mime in (None, "video/*"):
        try:
            r = client.models.generate_content(model=model, contents=types.Content(parts=[
                types.Part(file_data=types.FileData(file_uri=f"https://www.youtube.com/watch?v={v}", mime_type=mime),
                           video_metadata=types.VideoMetadata(start_offset="0s", end_offset="20s")),
                types.Part(text="Reply with the single word OK.")]),
                config=types.GenerateContentConfig(max_output_tokens=20))
            res = "OK " + (r.text or "").strip()[:20]
        except Exception as e:  # noqa: BLE001
            res = str(e)[:90].replace("\n", " ")
        print(f"{model} mime={mime}: {res}", flush=True)

# can the runner read the YouTube page at all (no cookies, no tricks)?
import yt_dlp  # noqa: E402
for name in ("L4 (worked 26/11)", "L5"):
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True}) as y:
            info = y.extract_info(f"https://www.youtube.com/watch?v={VIDS[name]}", download=False)
        print(f"yt-dlp {name}: OK {info.get('availability')} {info.get('duration')}s", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"yt-dlp {name}: {str(e)[:150]}", flush=True)
